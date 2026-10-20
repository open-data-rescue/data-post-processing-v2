#!/usr/bin/env -S uv run python
#

import datetime

import pandas as pd
import pytz

from data_post_processing.data_utils import (get_field_meta_panda,
                                             get_station_data_panda,
                                             get_station_field_ids,
                                             get_station_meta_data,
                                             store_panda)
from data_post_processing.iso_mapping import map_unit
from data_post_processing.logging import (configure_logging, get_file_logger,
                                          get_logger)
from data_post_processing.transcription_data_processing import (
    getProcessedDataValue, preProcess)

configure_logging()

# TODO: what is the table station_override ??
# TODO: logger for the errors & flags to the DB for data entries


def main():
    # NOTE: We can use bind to put in the information re the application
    # such as the day, type, transcription etc
    logger = get_logger()
    logger.debug("Application started")

    # Logs messages to a file in logs directory
    file_log = get_file_logger()

    # First, get station metadata information
    station_meta_data = get_station_meta_data()
    logger.debug("We have station meta data", station_meta_data=station_meta_data)

    # For each station in the database we will process the data entries
    for station in station_meta_data:
        logger.debug("Process Station", station=station.station_name)
        # Get the field ids used for this station
        data_fields_list = get_station_field_ids(station=station.station_name)
        # Get the field information for the data for the station
        field_meta_data = get_field_meta_panda(
            field_ids=data_fields_list["field_id"].to_numpy()
        )

        # Get the types with data for this station
        # data_types = get_station_field_types(station=station.stationName)
        logger.debug(
            "Data Fields & Types",
            data_fields_list=data_fields_list["field_id"].to_numpy(),
            field_meta_data=field_meta_data,
        )

        # dates = getDatesWithData(engine, stn_fields, station)

        # Process each field type that has the data
        for field_id in data_fields_list.field_id:
            # Dataframe for the cleaned up imperial and ISO values
            iso_list = pd.DataFrame(
                columns=[
                    "station_name",
                    "timezone",
                    "utc_offset",
                    "observation_datetime",
                    "utc_datetime",
                    "original_value",
                    "unit",
                    "value",
                    "iso_unit",
                    "field_key",
                    "field_id",
                    "annotation_id",
                    "transcription_id",
                    "page_id",
                ]
            )

            # Get the unit for the field
            unit = field_meta_data[
                field_meta_data.id == field_id
            ].measurement_unit_original.iloc[0]

            iso_unit = map_unit.get(unit, None)
            # Extract the ODR type for the measurement
            odr_type = field_meta_data[field_meta_data.id == field_id].odr_type.iloc[0]

            logger.debug(
                "Processing Data for",
                station_name=station.station_name,
                field_id=field_id,
                unit=unit,
                odr_type=odr_type,
            )

            if odr_type is None or unit == 'Cardinal direction' or unit == '' or unit is None or unit == 'hh:mm' or unit == 'text':
                logger.debug(
                    "Unknown ODR Type or Non-numerical unit",
                    odr_type=odr_type,
                    unit=unit,
                )
                continue

            # Get the data for the Station given the ORD type and Field id
            station_data = get_station_data_panda(
                station=station.station_name, odr_type=odr_type, field_id=field_id
            )

            # For each station process the current field
            for index, result in station_data.iterrows():
                #
                pre_iso_value = None
                if result.value is not None:
                    # Bind the file logger with the details for this result
                    res_log = file_log.bind(
                        transcription_id=result.transcription_id,
                        observation_date=result.observation_date,
                        result_day=result.observation_date.date(),
                        hour=f"{result.observation_date.hour:02d}:00:00",
                        field_id=result.field_id,
                        field_name=result.field_key,
                        value=result.value,
                    )

                    # Get the timezone based on the station offset
                    tz = datetime.timezone(
                        datetime.timedelta(hours=int(station.UTC_offset))
                    )
                    # Set the station TZ for the observation datetime
                    observation_date = result.observation_date.replace(tzinfo=tz)

                    # Determine the corrected value for the transcription
                    (pre_iso_value, flag) = preProcess(
                        value=result.value, unit=unit, logger=res_log
                    )

                    if pre_iso_value is not None:
                        # Get the cleaned up ISO measurement
                        (flag, correctedValue, error) = getProcessedDataValue(
                            flag=flag,
                            value=pre_iso_value,
                            data_entry_id=result.id,
                            field_id=field_id,
                            field_name=result.field_key,
                            odr_type=odr_type,
                            unit=unit,
                            keep_wind_cloud_type=True,
                            logger=res_log,
                        )

                        # Add to ISO list if there is a corrected value
                        if correctedValue is not None:
                            iso_list = pd.concat(
                                [
                                    iso_list,
                                    pd.DataFrame(
                                        [
                                            {
                                                "station_id": station.station_id,
                                                "station_name": station.station_name,
                                                "timezone": station.timezone,
                                                "utc_offset": station.UTC_offset,
                                                "observation_datetime": result.observation_date.replace(
                                                    tzinfo=tz
                                                )
                                                .replace(tzinfo=None)
                                                .replace(microsecond=0)
                                                .isoformat(),
                                                "utc_datetime": observation_date.astimezone(
                                                    pytz.utc
                                                )
                                                .replace(tzinfo=None)
                                                .replace(microsecond=0)
                                                .isoformat(),
                                                "original_value": pre_iso_value,
                                                "unit": unit,
                                                "value": correctedValue,
                                                "iso_unit": iso_unit,
                                                "field_key": result.field_key,
                                                "field_id": result.field_id,
                                                "annotation_id": result.annotation_id,
                                                "transcription_id": result.transcription_id,
                                                "page_id": result.page_id,
                                            }
                                        ]
                                    ),
                                ]
                            ).reset_index(drop=True)

            # Store the ISO / Clean lists in the database
            store_panda(pd=iso_list, name="odr_iso_data")
            # Also generate the SEF files?

            # Prevent other runs ...
            # break


if __name__ == "__main__":
    main()
