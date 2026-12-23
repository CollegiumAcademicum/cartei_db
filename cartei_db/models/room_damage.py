from typing import Optional

from sqlalchemy import Enum as SAEnum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized
from cartei_db.enums import DamageSize, RoomDamageLine
from cartei_db.models.damage_base import DamageColumns


class RoomDamage(DamageColumns, Historized, Base):
    __tablename__ = "room_damage"
    # The photo bytes stay out of the JSONB snapshot; photo_name shows a replacement.
    __history_exclude__ = {"photo_data"}

    room_id: Mapped[int] = mapped_column(ForeignKey("room.id"), nullable=False, index=True)
    line: Mapped[RoomDamageLine] = mapped_column(SAEnum(RoomDamageLine), nullable=False)
    size: Mapped[Optional[DamageSize]] = mapped_column(SAEnum(DamageSize), nullable=True)
