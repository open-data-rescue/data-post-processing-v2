"""

Database models.

Used for reading the data from the DB, these define the tables
along with the fields that they contain that we are interested in.

"""

from datetime import date, datetime
from decimal import Decimal
from typing import List

from sqlalchemy import Date, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# Base for all the models, allow for
# declarative definitions for the model
# database table
class Base(DeclarativeBase):
    pass


# Question - as this can have multiple rows what makes each distinct (no duplicates)
class MetaDataGlobal(Base):
    """The project Metadata."""

    __tablename__ = "odr_global_metadata"

    source: Mapped[str] = mapped_column(String(100))
    project: Mapped[str] = mapped_column(String(100))
    # TODO: can we use ISO values for this
    country: Mapped[str] = mapped_column(String(100))
    link: Mapped[str] = mapped_column(String(100))
    # Dummy primary key so we can use the ORM
    pkey: Mapped[int] = mapped_column(Integer, primary_key=True)


class StationMetaData(Base):
    """The Station Metadata."""

    __tablename__ = "odr_station_metadata"

    station_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    station_name: Mapped[str] = mapped_column(String(255))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    source_id: Mapped[str] = mapped_column(String(100))
    WMOID: Mapped[str] = mapped_column(String(50))
    MSCID: Mapped[str] = mapped_column(String(50))
    other_station_name: Mapped[str] = mapped_column(String(100))
    region: Mapped[str] = mapped_column(String(100))
    latitude: Mapped[Decimal] = mapped_column(Numeric(precision=7, scale=3))
    document_latitude: Mapped[str] = mapped_column(String(100))
    longitude: Mapped[Decimal] = mapped_column(Numeric(precision=7, scale=3))
    document_longitude: Mapped[str] = mapped_column(String(100))
    elevation: Mapped[Decimal] = mapped_column(Numeric(precision=10, scale=3))
    document_elevation: Mapped[str] = mapped_column(String(100))
    timezone: Mapped[str] = mapped_column(String(100))
    UTC_offset: Mapped[Decimal] = mapped_column(Numeric(precision=6, scale=3))
    document_country: Mapped[str] = mapped_column(String(255))
    additional_territory_designators: Mapped[str] = mapped_column(Text)
    observation_times_local: Mapped[str] = mapped_column(String(255))
    originator_organization: Mapped[str] = mapped_column(String(255))
    originator_name: Mapped[str] = mapped_column(String(255))
    originator_position: Mapped[str] = mapped_column(String(255))
    originator_address: Mapped[str] = mapped_column(Text)
    project: Mapped[str] = mapped_column(String(100))
    # relationship to global meta-data
    # meta_data: Mapped[MetaDataGlobal] = relationship(
    #     foreign_keys="MetaDataGlobal.project",
    #     primaryjoin="StationMetaData.project == MetaDataGlobal.project",
    #     viewonly=True
    # )


class Field(Base):
    """The Fields table."""

    __tablename__ = "fields"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    field_key: Mapped[str] = mapped_column(String(255))
    internal_name: Mapped[str] = mapped_column(String(255))
    odr_type: Mapped[str] = mapped_column(String(255))
    period: Mapped[str] = mapped_column(String(255))
    time_of_day: Mapped[str] = mapped_column(String(255))
    measurement_unit_original: Mapped[str] = mapped_column(String(255))
    measurement_unit_si: Mapped[str] = mapped_column(String(255))
    data_type: Mapped[str] = mapped_column(String(255))


class Annotation(Base):
    """The Annotations table."""

    __tablename__ = "annotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    transcription_id: Mapped[int] = mapped_column(Integer, nullable=False)
    page_id: Mapped[int] = mapped_column(Integer, nullable=False)
    observation_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=False)

    transcription: Mapped[Transcription] = relationship(
        foreign_keys="Annotation.transcription_id",
        primaryjoin="Annotation.transcription_id == Transcription.id",
        viewonly=True,
    )
    data_entries: Mapped[List["DataEntry"]] = relationship(
        foreign_keys="DataEntry.annotation_id",
        primaryjoin="Annotation.id == DataEntry.annotation_id",
        viewonly=True,
    )


class Transcription(Base):
    """The Transcriptions table."""

    __tablename__ = "transcriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    page_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=False)

    user: Mapped[User] = relationship(
        foreign_keys="Transcription.user_id",
        primaryjoin="Transcription.user_id == User.id",
        viewonly=True,
    )
    page: Mapped[Page] = relationship(
        foreign_keys="Transcription.page_id",
        primaryjoin="Transcription.page_id == Page.id",
        viewonly=True,
    )
    annotations: Mapped[List["Annotation"]] = relationship(
        foreign_keys="Transcription.id",
        primaryjoin="Transcription.id == Annotation.transcription_id",
        viewonly=True,
    )


class DataEntry(Base):
    """The Data Entries table."""

    __tablename__ = "data_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=True)
    annotation_id: Mapped[int] = mapped_column(Integer, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    # TODO FK
    page_id: Mapped[int] = mapped_column(Integer, nullable=False)
    # TODO FK
    field_id: Mapped[int] = mapped_column(Integer, nullable=False)

    user: Mapped["User"] = relationship(
        foreign_keys="User.id",
        primaryjoin="DataEntry.user_id == User.id",
    )
    annotation: Mapped["Annotation"] = relationship(
        foreign_keys="Annotation.id",
        primaryjoin="DataEntry.annotation_id == Annotation.id",
        viewonly=True,
    )


class PageInfo(Base):
    __tablename__ = "page_infos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    page_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    location: Mapped[str] = mapped_column(String(255))


class Page(Base):
    """The Pages table."""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_file_name: Mapped[str] = mapped_column(String(255), nullable=True)

    transcriptions: Mapped[List["Transcription"]] = relationship(
        foreign_keys="Page.id",
        primaryjoin="Page.id == Transcription.page_id",
        viewonly=True,
    )


class User(Base):
    """The Users table."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=True)

    transcriptions: Mapped[List["Transcription"]] = relationship(
        foreign_keys="User.id",
        primaryjoin="User.id == Transcription.user_id",
        viewonly=True,
    )
    date_entries: Mapped[List["DataEntry"]] = relationship(
        foreign_keys="User.id",
        primaryjoin="User.id == DataEntry.user_id",
        viewonly=True,
    )
