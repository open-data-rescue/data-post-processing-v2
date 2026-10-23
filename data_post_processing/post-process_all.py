#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# %% packages
import argparse
import datetime

# import json
import numpy as np
import os
import pandas as pd
import pymysql
import sqlalchemy
from sqlalchemy.sql import select
from sqlalchemy import text
from sqlalchemy import URL
import statistics

# %% internal scripts
import db_connection as db  # subroutine to connect to the database
import get_metadata as gm
import iso_mapping as im  # subroutine with maps for cloud and weather codes
import time_utils as tu  # subroutine to get times
import transcription_data_processing as td  # subroutine to clean, validate and convert data
import warnings

warnings.simplefilter(action="ignore", category=FutureWarning)
from dateutil.parser import parse


# %% define functions here
def isEmptyValue(value):
    if value is None:
        return False
    v = value.lower()
    if "empty" in v or v == "-":
        return True
    return False


def getDatesWithData(engine, fields_id, station):
    dates = []
    for field in fields_id.id:
        querytext = (
            "select a.observation_date, de1.value from annotations a join data_entries de1 on (de1.annotation_id=a.id and de1.field_id="
            + str(field)
            + ") join pages p on (p.id=a.page_id) join page_infos pi2 on pi2.page_id = de1.page_id where a.page_id in (select pp.id from pages pp where location = '"
            + str(station)
            + "') order by a.observation_date asc, a.updated_at desc ;"
        )
        with engine.connect() as conn:
            query = conn.execute(text(querytext))
            results = query.fetchall()
            for result in results:
                value = result[1]
                date = result[0].replace(hour=0, minute=0, second=0)
                if date not in dates and isEmptyValue(value) == False:
                    dates.append(date)
            conn.close()
    return dates


# %% basic cleanup -remove symbols from number fields, check decimals...
# ## ADD /CHECK FIELD TABLE FOR SUPPOSED VARIABLE TYPE - STRING, INTEGER, DECIMAL, ETC
# if field numeric, check for characters, decimals


def preProcess_num(
    value, debugLog, result_day, fields, odr_type, transcription_id, unit, error_code
):
    if value is not None:
        value = value.casefold()
        correctedValue = value

    ##   add in remove extra characters

    #  vxariables where empty is not missing but no value or zero value, e.g. precipitation, wind
    # odr_type: nl_mean, pr,sd, ss, swe,w_anem,w_anem24,wf,
    if (
        odr_type == "pr"
        or odr_type == "rr"
        or odr_type == "sd"
        or odr_type == "swe"
        or odr_type == "ss"
        or odr_type == "w"
        or odr_type == "w_anom"
        or odr_type == "wf"
        or odr_type == "nl"
        or odr_type == "nl_mean"
        or odr_type == "cd"
        or odr_type == "wf"
    ) and (value == "empty" or value == "dot"):
        error_code = 102
        return ("0", "empty", error_code)
    elif unit == "in" and value == "None":
        error_code = 102
        return ("0", "empty", error_code)

    # Handle the case where the data is considered as missing
    missing_terms = [
        "not.taken",
        "not taken",
        "unknown symbol",
        "retracted",
        "-999",
        "none",
        "no grass",
        "no place",
        "suspended",
        "abt on duty",
    ]
    instrument_error_terms = [
        "out of order",
        "out.of.order",
        "broken",
        "unserviceable",
        "-888",
        "incorrect",
        "not reliable",
        "covered in snow",
        "covered with snow",
        "observer",
        "no error",
    ]

    if (
        value is None
        or value == "-"
        or value == " "
        or value == ""
        or any([x.lower() in value for x in missing_terms])
    ):
        correctedValue = "-999"
        flag = "missing"
        error_code = 10

    elif any([x.lower() in value for x in instrument_error_terms]):
        correctedValue = "-999"
        flag = "instrument error"
        error_code = 31
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    elif "illegible" in value and "cirrus" not in value:
        correctedValue = "-999"
        error_code = 30
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    elif "illegible" in value:
        correctedValue = "-999"
        flag = "illegible"
        error_code = 30
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    else:
        correctedValue = value
        flag = "None"
        error_code = 0
    return (correctedValue, flag)


def preProcess_int(
    value, debugLog, result_day, fields, odr_type, transcription_id, unit, error_code
):
    if value is not None:
        value = value.casefold()
        correctedValue = value

    #  variables where empty is not missing but no value or zero value, e.g. precipitation, wind
    # odr_type: n, nl,cv,hv,skc,
    if (
        odr_type == "n"
        or odr_type == "nl"
        or odr_type == "cv"
        or odr_type == "hv"
        or odr_type == "skc"
        or odr_type == "wf"
    ) and (value == "empty" or value == "dot"):
        error_code = 102
        return ("0", "empty", error_code)
    elif unit == "in" and value == "None":
        error_code = 102
        return ("0", "empty", error_code)

    # Handle the case where the data is considered as missing
    missing_terms = [
        "not.taken",
        "not taken",
        "unknown symbol",
        "retracted",
        "-999",
        "none",
        "no grass",
        "no place",
        "suspended",
        "abt on duty",
    ]
    instrument_error_terms = [
        "out of order",
        "out.of.order",
        "broken",
        "unserviceable",
        "-888",
        "incorrect",
        "not reliable",
        "covered in snow",
        "covered with snow",
        "observer",
        "no error",
    ]

    if (
        value is None
        or value == "-"
        or value == " "
        or value == ""
        or any([x.lower() in value for x in missing_terms])
    ):
        correctedValue = "-999"
        flag = "missing"
        error_code = 10

    elif any([x.lower() in value for x in instrument_error_terms]):
        correctedValue = "-999"
        flag = "instrument error"
        error_code = 31
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    elif "illegible" in value and "cirrus" not in value:
        correctedValue = "-999"
        flag = "illegible"
        error_code = 30
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    elif "illegible" in value:
        correctedValue = "-999"
        flag = "illegible"
        error_code = 30
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    else:
        correctedValue = value
        flag = "None"
    return (correctedValue, flag, error_code)


def preProcess_char(
    value, debugLog, result_day, fields, odr_type, transcription_id, unit, error_code
):
    if value is not None:
        value = value.casefold()
        correctedValue = value
    if unit == "text" and value is not None:
        return (value, None)
    #  variables where empty is not missing but no value or zero value, e.g. precipitation, wind
    # au,c,ch,cl,cd,dd,hd,pr_Type
    if (
        odr_type == "au",
        odr_type == "c"
        or odr_type == "cd"
        or odr_type == "ch"
        or odr_type == "ste"
        or odr_type == "cl"
        or odr_type == "dd"
        or odr_type == "hd"
        or odr_type == "hv"
        or odr_type == "pr_type"
        or odr_type == "stb"
        or odr_type == "rtb"
        or odr_type == "rte"
        or odr_type == "ptb"
        or odr_type == "pte",
    ) and (value == "empty" or value == "dot"):
        error_code = 102
        return ("0", "empty", error_code)
    elif unit == "direction" and value == "empty":
        error_code = 102
        return ("calm", "empty", error_code)

    # Handle the case where the data is considered as missing
    missing_terms = [
        "not.taken",
        "not taken",
        "unknown symbol",
        "retracted",
        "-999",
        "none",
        "no grass",
        "no place",
        "suspended",
        "abt on duty",
    ]
    instrument_error_terms = [
        "out of order",
        "out.of.order",
        "broken",
        "unserviceable",
        "-888",
        "incorrect",
        "not reliable",
        "covered in snow",
        "covered with snow",
        "observer",
        "no error",
    ]

    if (
        value is None
        or value == "-"
        or value == " "
        or value == ""
        or any([x.lower() in value for x in missing_terms])
    ):
        correctedValue = "-999"
        error_code = 10
        flag = "missing"

    elif any([x.lower() in value for x in instrument_error_terms]):
        correctedValue = "-888"
        flag = "instrument error"
        error_code = 31
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    elif "illegible" in value and "cirrus" not in value:
        correctedValue = "-888"
        flag = "illegible"
        error_code = 30
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    elif "illegible" in value:
        correctedValue = "-888"
        flag = "illegible"
        error_code = 30
        debugLog.write(
            "\tTranscriptionID: "
            + str(transcription_id)
            + " "
            + "Invalid data: "
            + value
            + " on "
            + result_day.strftime(dateFormat)
            + "\tField: "
            + fields["id"]
            + " - "
            + fields["name"]
            + "\n"
        )

    else:
        correctedValue = value
        flag = "None"
    return (correctedValue, flag, error_code)


def removeDuplicates(data, project):
    #

    print("Removing Duplicates")
    counter = 0
    checked_values = {}
    # error_code =

    # power user IDs should be in the config
    if project.lower == "draw":
        power_users = (7, 393)
    else:
        power_users = (3, 5, 26, 32, 36)

    ## find transcription id of duplicate data
    duplicates = data[
        data.duplicated(subset=["field_id", "observation_date"], keep=False)
    ]

    for index, row in duplicates.iterrows():
        print(
            row["observation_date"],
            row["page_id"],
            row["field_id"],
            row["user_id"],
            row["updated_at"],
        )
        date_dup = row["observation_date"]
        # pid_dup = row['page_id']
        fid_dup = row["field_id"]
        #  merge into one field date+field_id
        dup_data = pd.DataFrame(
            data.loc[
                (data["observation_date"] == date_dup) & (data["field_id"] == fid_dup)
            ]
        )
        # print(date_dup, fid_dup,dup_data)
        dup_data_counts = dup_data["value"].value_counts()
        dup_data_counts = dup_data_counts[dup_data_counts > 1]
        # take the mode value if at least there are 2 duplicates with the same value
        v = None

        if len(dup_data_counts > 0):
            # get modal value
            if len(dup_data["value"].mode()) == 1:
                v = dup_data["value"].mode().iloc[0]
            else:
                print(dup_data["value"].mode())
        else:
            # take value from user X first
            for user_id in power_users:
                if (
                    v is None
                    and len(
                        dup_data[dup_data.user_id == user_id]
                        .sort_values(by=["updated_at"], ascending=False)
                        .value
                    )
                    > 0
                ):
                    v = (
                        dup_data[dup_data.user_id == user_id]
                        .sort_values(by=["updated_at"], ascending=False)
                        .value.iloc[0]
                    )

        if v is None:
            # this means that all values were different, and no power user - take latest data
            v = dup_data.sort_values(by=["updated_at"]).value.iloc[0]

        counter += 1
        if (counter % 1000) == 0:
            print(".", end="")
        if (counter % 50000) == 0:
            print("")

        # ensure that all values in the dataframe are set to the value we wanted to have
        data.loc[
            (data.observation_date == date_dup) & (data.field_id == fid_dup), "value"
        ] = v
    print("")
    return data.drop_duplicates(subset=["field_id", "observation_date"])


# %% testing script with one station

# stuff to decide (set up in argparse)
dataset = "DRAW"
useCsv = False
keep_wind_cloud_type = True
useUtcOffset = True

# %% connect to db
dbHost = os.getenv("localhost")
dbPort = 3306
dbUser = os.getenv("db_root")
dbPasswd = os.getenv("db_password_root")
dbDB = "DRAW"

mydb = pymysql.connect(
    host=dbHost, port=dbPort, user=dbUser, password=dbPasswd, database=dbDB
)

url = URL.create(
    "mysql+mysqlconnector",
    username=dbUser,
    host=dbHost,
    port=dbPort,
    password=dbPasswd,
    database=dbDB,
)

engine = sqlalchemy.create_engine(url)


# %%
# First, get station metadata information (turn in function get_metadata)
# query = "select mg.source, mg.project, ms.stationName, mg.country, ms.latitude, ms.longitude, ms.elevation, mg.link, \
#     ms.timeZone, ms.UTCoffset from metadata_global mg join MetadataStations ms on ms.project = mg.project ;"

query = "select sm.source, o.project, sm.station_name, sm.country, sm.latitude, sm.longitude, sm.elevation, o.link, sm.timeZone, sm.UTCoffset from station_metadata sm join organization o on sm.project = o.project;"

with engine.connect() as conn:
    metadata = pd.read_sql(query, conn)


project = metadata.at[0, "project"]
stations = metadata.station_name.unique()
# %%
if project == "NORTHERN":
    stationOverrides = pd.DataFrame(
        columns=[
            "stationName",
            "overrideType",
            "odr_type",
            "fromDate",
            "toDate",
            "initialValue",
            "overrideValue",
        ]
    )
    query = (
        "select stationName, overrideType, odr_type, fromDate, toDate, initialValue, overrideValue \
     from station_override"
    )
    with engine.connect() as conn:
        stationOverrides = pd.read_sql(query, conn)
    conn.close()
else:
    conn.close()
if project == "DRAW":
    metadata = metadata.rename(columns={"station_name": "stationName"})
# %% then get fields metadata from database
# fetch all field types from database

query = "select id, field_key, internal_name, odr_type, period, time_of_day, measurement_unit_original, measurement_unit_si, data_type  from fields f ;"

with engine.connect() as conn:
    fields_meta = pd.read_sql(query, conn)
conn.close()

odr_types = pd.DataFrame(fields_meta.loc[:, "odr_type"])
odr_types = odr_types.dropna()
odr_types = np.unique(odr_types)
field_ids = pd.DataFrame(fields_meta.loc[:, "id"])
field_ids = field_ids.dropna()
field_ids = np.unique(field_ids)


# %% get user statistics - number of entries per user (turn into function)
querytext = (
    "select user_id,count(value) from data_entries de join users u on  de.user_id = u.id  \
    group by user_id order by count(value) desc ;"
)

with engine.connect() as conn:
    users = pd.read_sql(querytext, conn)
conn.close()
# %% run if getting data from database
## for testing only
if project != "DRAW":
    for station in stations:
        print(station)
        querytext = (
            "select pi2.location, a.observation_date, de1.value, f.odr_type, f.measurement_unit_original,f.field_key, field_id, de1.id, de1.annotation_id, a.transcription_id, de1.page_id, p.image_file_name,t.user_id, t.created_at, t.updated_at from annotations a join data_entries de1 on (de1.annotation_id=a.id) join pages p on (p.id=a.page_id) join fields f on de1.field_id = f.id join page_infos pi2 on (pi2.page_id = de1.page_id) join transcriptions t on (t.id = a.transcription_id) where a.page_id in (select id from pages where location='"
            + station
            + "') order by a.observation_date asc, a.updated_at desc;"
        )
        # debugLog.write(query+"\n")
        # TODO: THIS THROWS AWAY ALL BUT THE LAST QUERY ... WHY
        with engine.connect() as conn:
            data = pd.read_sql(querytext, conn)
            conn.close()
else:
    querytext = "select a.observation_date, de1.value, f.odr_type, f.measurement_unit_original,f.field_key, field_id, de1.id, de1.annotation_id, a.transcription_id, de1.page_id, p.image_file_name,t.user_id, t.created_at, t.updated_at from annotations a join data_entries de1 on (de1.annotation_id=a.id) join pages p on (p.id=a.page_id) join fields f on de1.field_id = f.id join transcriptions t on (t.id = a.transcription_id) order by a.observation_date asc, a.updated_at desc;"
    # debugLog.write(query+"\n")
    with engine.connect() as conn:
        data = pd.read_sql(querytext, conn)
        conn.close()

data.observation_date = data.observation_date.astype(str)
# %%
if project != "DRAW":
    data = data.rename(columns={"location": "stationName"})
else:
    # add in location column
    data["stationName"] = stations[0]
    station = stations[0]

    # %%
    # if useCsv: # use if reading in from off-line csv files
    #    path = '/Users/vicky/WorkGreen/ACRE-Canada/ECCC_work/data_output/transform_manual_csv/'
    #    file = 'fortsimpson_1849-1850_in.csv'
    #    data = pd.read_csv(path+file)

    data_fields_list = data.field_id.unique()
    data_odr_list = data.odr_type.unique()

    fields_list = pd.DataFrame(data.field_id.unique())
    fields_list.columns = ["field_id"]

    # station = data.loc[1, 'StationName']
    # stations = [(station)] #???

    utcOffset = 0
    if useUtcOffset:
        utcOffset = float(metadata[metadata.stationName == station].UTCoffset.iloc[0])
    timezone = metadata[metadata.stationName == station].timeZone.iloc[0]

    odr_list = pd.DataFrame(data.odr_type.unique())
    odr_list.columns = ["odr_type"]
    # %% initial settings
    dateFormat = "%Y-%m-%d"
    debugLog = open(station + ".log", "w")  # log with error notes
    value = None  # inititalize values as None

    # data=removeDuplicates(data, project)

    # %% go through values by field type

    stn_fields = fields_meta[fields_meta.id.isin(data_fields_list)]
    dates = getDatesWithData(engine, stn_fields, station)
    # Go through each odr type of the station

    # %% set up dataframe and file names for output
    # set up dataframe for cleaned data, original units
    df_clean = pd.DataFrame(
        columns=[
            "StationName",
            "Timezone",
            "UTCoffset",
            "ObservationDate",
            "UTCDate",
            "value",
            "unit",
            "field_key",
            "fieldID",
            "annotationID",
            "transcriptionID",
            "pageID",
        ]
    )
    # set up dataframe for cleaned data, iso units
    df_iso = pd.DataFrame(
        columns=[
            "StationName",
            "Timezone",
            "UTCoffset",
            "ObservationDate",
            "UTCDate",
            "origValue",
            "value",
            "unit",
            "field_key",
            "fieldID",
            "annotationID",
            "transcriptionID",
            "pageID",
        ]
    )

    # filenames for csv file
    filename_clean = (
        metadata.at[0, "source"]
        + "_"
        + metadata.at[0, "project"]
        + "_"
        + station
        + "_"
        + "clean"
        + ".csv"
    )
    # df_clean.to_csv(filename_clean)

    filename_iso = (
        metadata.at[0, "source"] + "_" + metadata.at[0, "project"] + "_" + station + "_"
        "iso" + ".csv"
    )
    # df_iso.to_csv(filename_iso)

    clean_list = []
    iso_list = []
    # %%
    for type in stn_fields.odr_type.unique():
        print(type)
        # name of tsv (sef) file starts to be composed here
        # set "2", etc to match station
        filename = (
            metadata.at[0, "project"]
            + "_"
            + metadata.at[0, "source"]
            + "_"
            + station
            + "_"
        )
        t = type
        type_result_set = []
        type_error_set = []

        field_id = stn_fields.loc[stn_fields["odr_type"] == t, "id"]

        # we want to go through the list of fields that are assoiated to the type
        field_ids = stn_fields[stn_fields.odr_type == t].id
        for field in field_ids:
            timeOfDay = stn_fields[stn_fields.id == field].time_of_day.iloc[0]
            unit = stn_fields[stn_fields.id == field].measurement_unit_original.iloc[0]
            data_type = stn_fields[stn_fields.id == field].data_type.iloc[0]
            print(field, timeOfDay, unit)
            results = data[(data.odr_type == t) & (data.field_id == field)].sort_values(
                by="observation_date"
            )
            previous_result_day = None
            for index, result in results.iterrows():
                flag = "passed"
                result_day = parse(result.observation_date)
                value = result.value
                data_entry_id = result.id
                image_file_name = result.image_file_name
                transcription_id = result.transcription_id
                station_name = result.StationName
                field_name = result.field_key
                field_id = result.field_id
                odr_type = t
                annotation_id = result.annotation_id
                page_id = result.page_id
                fields = {"id": str(field), "name": field_name}
                #  print(value)
                if value == "":
                    value = None
                    error_code = 0
                # if more than one transcription take the most recent
                if previous_result_day is None or (
                    result_day != previous_result_day and value is not None
                ):
                    error = None
                    result_day = result_day.replace(hour=0)
                    result_day = result_day.replace(minute=0)
                    (period, non_utc_result_day, hour, minute) = tu.getUTCResultDay(
                        0, stationOverrides, t, timeOfDay, result_day, station_name
                    )
                    (period, utc_result_day, hour, minute) = tu.getUTCResultDay(
                        utcOffset,
                        stationOverrides,
                        t,
                        timeOfDay,
                        result_day,
                        station_name,
                    )
                    unit = tu.getUnit(
                        stationOverrides, unit, t, result_day, station_name
                    )
                    result_datetime = tu.getDateTimeResult(
                        stationOverrides, t, timeOfDay, result_day, station_name
                    )

                    # Transform and validate data into SI
                    error_prefix = (
                        "Field: "
                        + str(field_id)
                        + " - "
                        + field_name
                        + "\t"
                        + result_day.strftime("%Y-%m-%d")
                        + " "
                        + str(hour)
                        + ":00:00\t "
                        + str(value)
                        + "\t"
                    )

                    # if t=="pr" and value!="Empty":
                    #    print ("what is going on I wonder")
                    # Pre-processing value entry
                    if value is not None:
                        (correctedValue, flag) = td.preProcess(
                            value,
                            debugLog,
                            result_day,
                            dates,
                            fields,
                            transcription_id,
                            unit,
                        )
                        pre_iso_value = correctedValue
                        #  write cleaned value to dataframe
                        new_row_clean = (
                            station_name,
                            timezone,
                            str(utcOffset),
                            non_utc_result_day,
                            utc_result_day,
                            str(pre_iso_value),
                            unit,
                            field_name,
                            str(field_id),
                            str(annotation_id),
                            str(transcription_id),
                            str(page_id),
                        )
                        # df_clean.loc[i] = new_row_clean
                        clean_list.append(new_row_clean)

                        debugLog.write(
                            station_name
                            + ","
                            + str(utc_result_day)
                            + ","
                            + str(pre_iso_value)
                            + ","
                            + field_name
                            + ", "
                            + str(field_id)
                            + ","
                            + str(annotation_id)
                            + ","
                            + str(transcription_id)
                            + ","
                            + str(page_id)
                            + "\n"
                        )
                    else:
                        pre_iso_value = None

                    if pre_iso_value is not None:
                        (flag, correctedValue, error) = td.getProcessedDataValue(
                            flag,
                            unit,
                            pre_iso_value,
                            error_prefix,
                            data_entry_id,
                            debugLog,
                            t,
                            transcription_id,
                            result_day,
                            fields,
                            hour,
                            keep_wind_cloud_type,
                        )

                        # #write ISO value to table in database
                        if correctedValue is not None:
                            new_row_iso = (
                                station_name,
                                timezone,
                                str(utcOffset),
                                non_utc_result_day,
                                utc_result_day,
                                str(pre_iso_value),
                                str(correctedValue),
                                unit,
                                str(field_name),
                                str(field_id),
                                str(annotation_id),
                                str(transcription_id),
                                str(page_id),
                            )
                            # df_iso.loc[j] = new_row_iso
                            iso_list.append(new_row_iso)

                        # build line to be written to SEF file
                        resultAsString = (
                            utc_result_day.strftime("%Y")
                            + "\t"
                            + str(utc_result_day.strftime("%m"))
                            + "\t"
                            + str(utc_result_day.strftime("%d"))
                            + "\t"
                            + str(utc_result_day.strftime("%H"))
                            + "\t"
                            + str(minute)
                            + "\t"
                            + str(period)
                            + "\t"
                            + str(correctedValue)
                            + "\t|"
                            + "\torig="
                            + str(value)
                            + " "
                            + str(unit)
                            + "|Local time: "
                            + str(timeOfDay)
                            + "|QC flag: "
                            + str(flag)
                            + "|Image File: "
                        )
                        if image_file_name is None:
                            resultAsString += "None"
                        else:
                            resultAsString += str(image_file_name)
                        resultAsString += "\n"
                        #  "|link: https://eccc.opendatarescue.org/en/transcriptions/"+str(transcription_id)+"/edit\n"
                        # print(resultAsString)
                        type_result_set.append(resultAsString)
                        if error is not None:
                            type_error_set.append(error)
                            error = None
                previous_result_day = result_day

        if len(type_result_set) > 0:
            sorted_type_results = sorted(type_result_set)  # sort results by date
            # need the start and end dates for naming the SEF file
            # Get start
            start_found = 0
            index_start = 0
            while start_found == 0 and index_start < len(type_result_set):
                entry_value = sorted_type_results[index_start].split("\t")[6]
                if (
                    entry_value == "-999"
                ):  # we want to remove the leading -999 ato make the SEF file more compact
                    index_start += 1
                else:
                    start_found = 1
            # Get end
            end_found = 0
            index_end = -1
            while end_found == 0 and index_end > -len(type_result_set):
                entry_value = sorted_type_results[index_end].split("\t")[6]
                if (
                    entry_value == "-999"
                ):  # we want to remove the trailing -999 ato make the SEF file more compact
                    index_end -= 1
                else:
                    end_found = 1

            if index_start < len(type_result_set):
                startStr = sorted_type_results[index_start].split("\t")
                filename = filename + startStr[0] + "-" + startStr[1] + "_"
                endStr = sorted_type_results[index_end].split("\t")
                # complete the building of the SEF filename
                filename = filename + endStr[0] + "-" + endStr[1] + "-" + t + ".tsv"
                print(filename)
                f = open(filename, "w", encoding="utf-8")
                #  write the metadata for the SEF file
                f.write("SEF\t1.0.0\n")
                f.write("ID\t" + station + "\n")
                f.write("Name\t" + station + "\n")
                f.write(
                    "Lat\t"
                    + str(metadata[metadata.stationName == station].latitude)
                    + "\n"
                )
                f.write(
                    "Lon\t"
                    + str(metadata[metadata.stationName == station].longitude)
                    + "\n"
                )
                f.write(
                    "Alt\t"
                    + str(metadata[metadata.stationName == station].elevation)
                    + "\n"
                )
                f.write(
                    "Source\t"
                    + str(metadata[metadata.stationName == station].source)
                    + "\n"
                )
                f.write(
                    "Link\t"
                    + str(metadata[metadata.stationName == station].link)
                    + "\n"
                )
                f.write("Vbl\t" + t.split("_")[0] + "\n")
                f.write("Stat\t")
                if "mean" in t:
                    f.write("mean\n")
                else:
                    f.write("point\n")
                f.write(
                    "Unit\t"
                    + str(
                        stn_fields[stn_fields.id == field].measurement_unit_si.iloc[0]
                    )
                    + "\n"
                )
                f.write("Meta\t")
                # indicate whether the pressure has been temperature gravity corrected
                # if (sub_type=='PGC_PTC'):
                #    f.write("PGC=Y\tPTC=Y\t")
                # elif (sub_type=='PGC'):
                #    f.write('PGC=Y\t')
                # elif (sub_type=='PTC'):
                #    f.write('PTC=Y\t')
                # else:
                #   f.write("NO")
                # f.write("Observer Name="+str(observer_name))
                f.write("\tUTCOffset=")  # indicate if the time is in UTC or local
                if utcOffset != 0:
                    f.write("Applied\tUTCOffset=" + str(utcOffset))  # UTC time
                else:
                    f.write("NO")  # local time
                f.write("\n")
                f.write("Year\tMonth\tDay\tHour\tMinute\tPeriod\tValue\t|\tMeta\n")
                index = 0
                for res in sorted_type_results:
                    if index >= index_start and index <= index_end + len(
                        sorted_type_results
                    ):
                        f.write(res)  # write the main body of the SEF file
                    index += 1
        if len(type_error_set) > 0:
            error_filename = (
                str(metadata[metadata.stationName == station].source)
                + "_"
                + str(metadata[metadata.stationName == station].project)
                + "_"
                + station
                + "_"
                + t
                + ".err"
            )
            error_file = open(error_filename, "w")
            for err in type_error_set:
                error_file.write(err)

        df_clean = pd.DataFrame(
            clean_list,
            columns=[
                "StationName",
                "Timezone",
                "UTCoffset",
                "ObservationDate",
                "UTCDate",
                "value",
                "unit",
                "field_key",
                "fieldID",
                "annotationID",
                "transcriptionID",
                "pageID",
            ],
        ).astype("string")
        df_iso = pd.DataFrame(
            iso_list,
            columns=[
                "StationName",
                "Timezone",
                "UTCoffset",
                "ObservationDate",
                "UTCDate",
                "origValue",
                "value",
                "unit",
                "field_key",
                "fieldID",
                "annotationID",
                "transcriptionID",
                "pageID",
            ],
        ).astype("string")

        df_clean.to_csv(filename_clean, encoding="utf-8", index=False, mode="a")
        df_iso.to_csv(filename_iso, encoding="utf-8", index=False, mode="a")
        print("write csv")

        with engine.connect() as conn:
            df_clean.to_sql("data_clean", conn, None, "append", chunksize=1000)
            df_iso.to_sql("data_iso", conn, None, "append", chunksize=1000)

        conn.close()
