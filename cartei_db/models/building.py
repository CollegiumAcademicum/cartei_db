from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized


class Building(Historized, Base):
    """A CA house. Its postal address is the flat address on documents such
    as the Wohnungsgeberbescheinigung."""

    __tablename__ = "building"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    street: Mapped[str] = mapped_column(String, nullable=False)
    postal_code: Mapped[str] = mapped_column(String(5), nullable=False)
    city: Mapped[str] = mapped_column(String, nullable=False)
