"""Database utls."""

import array

import pandas
import sqlalchemy as sa
from sqlalchemy.orm import Session

from data_post_processing.database import db
from data_post_processing.models import (
    Annotation,
    DataEntry,
    Field,
    MetaDataGlobal,
    Page,
    PageInfo,
    StationMetaData,
    Transcription,
    User,
)


#
# Get the meta data for the project, a project also includes the
#
def get_project_meta_data() -> StationMetaData | None:
    sess = Session(db)
    md = sess.query(MetaDataGlobal).first()

    return md


#
# Get the meta data for the Stations
#
def get_station_meta_data() -> StationMetaData | None:
    sess = Session(db)
    # Get the first station
    md = sess.query(StationMetaData).all()

    return md


#
# Get the Field meta data as a Panda DataFrame
#
def get_field_meta_panda(field_ids: array) -> pandas.DataFrame | None:
    sql = (
        sa.select(Field)
        .where(Field.id.in_(field_ids))
        .where(Field.odr_type.is_not(None))
    )

    df = pandas.read_sql_query(sql=sql, con=db)

    return df


#
# Get the count of data entries per user
#
def get_entries_per_user():
    sess = Session(db)

    res = (
        sess.query(
            User.id,
            User.display_name,
            sa.func.count(DataEntry.id).label("count"),
        )
        .join(User, User.id == DataEntry.user_id)
        .group_by(DataEntry.user_id)
        .all()
    )

    return res


#
def get_station_field_ids(station: str, multiple: bool = False):
    sql = (
        sa.select(DataEntry.field_id)
        .join(Field, Field.id == DataEntry.field_id)
        .filter(Field.odr_type != None, Field.odr_type != "")
        .order_by(DataEntry.field_id.asc())
    )

    if multiple:
        sql = (
            sql.join(
                Annotation,
                Annotation.id == DataEntry.annotation_id,
            )
            .join(
                Page,
                Page.id == Annotation.page_id,
            )
            .join(PageInfo, PageInfo.page_id == Page.id)
            .where(PageInfo.location == station)
        )

    sql = sql.distinct()

    # sess = Session(db)
    # res = sess.execute(sql)

    # return res

    df = pandas.read_sql_query(sql=sql, con=db)

    return df


#
#
#
def get_station_field_types(station: str, multiple: bool = False):
    sql = (
        sa.select(Field.odr_type)
        .join(
            DataEntry,
            DataEntry.field_id == Field.id,
        )
        .filter(Field.odr_type != None, Field.odr_type != "")
        .order_by(Field.odr_type.asc())
    )

    if multiple:
        sql = (
            sql.join(
                Annotation,
                Annotation.id == DataEntry.annotation_id,
            )
            .join(
                Page,
                Page.id == Annotation.page_id,
            )
            .join(PageInfo, PageInfo.page_id == Page.id)
            .where(PageInfo.location == station)
        )

    sql = sql.distinct()

    # sess = Session(db)
    # res = sess.execute(sql)

    # return res

    df = pandas.read_sql_query(sql=sql, con=db)

    return df


#
# Get the data for the Station for the given field
# order by the observation and updated at dates
#
# TODO: if there are multiple transcriptions for the same page take the newest one
#
def get_station_data_panda(
    station: str, odr_type: str, field_id: int, multiple: bool = False
) -> pandas.DataFrame | None:

    sql = (
        sa.select(
            sa.func.concat(station).label("station"),
            Annotation.observation_date.label("observation_date"),
            DataEntry.value,  # lower
            Field.odr_type,
            Field.measurement_unit_original,
            Field.field_key,
            DataEntry.field_id,
            DataEntry.id,
            DataEntry.annotation_id,
            Annotation.transcription_id,
            DataEntry.page_id,
            Page.image_file_name,
            Transcription.user_id,
            Transcription.created_at.label("created_at"),
            Transcription.updated_at.label("updated_at"),
        )
        .join(
            DataEntry,
            DataEntry.annotation_id == Annotation.id,
        )
        .join(
            Page,
            Page.id == Annotation.page_id,
        )
        .join(
            Field,
            Field.id == DataEntry.field_id,
        )
        .join(
            Transcription,
            Transcription.id == Annotation.transcription_id,
        )
        .filter(Field.odr_type == odr_type, DataEntry.field_id == field_id)
        .filter(
            # Exclude values that are "empty" or just have "-"
            sa.func.lower(DataEntry.value) != "empty",
            DataEntry.value != "-",
        )
        .order_by(Annotation.observation_date.asc())
        .order_by(Annotation.updated_at.desc())
    )

    # if we have multiple stations then we select just the pages
    # for the desired station
    if multiple:
        sql = sql.join(PageInfo, PageInfo.page_id == Page.id).where(
            PageInfo.location == station
        )

    df = pandas.read_sql_query(sql=sql, con=db)

    return df


def store_panda(pd: pandas.DataFrame, name: str):
    # iso_list.to_sql("odr_iso_data_iso", conn, None, "append", chunksize=1000)
    pd.to_sql(name=name, con=db, if_exists="append", index=False, chunksize=1000)
