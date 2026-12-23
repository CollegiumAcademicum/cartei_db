from typing import Optional

from sqlalchemy import Enum as SAEnum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized
from cartei_db.enums import DamageSize, WGDamageLine
from cartei_db.models.damage_base import DamageColumns


class WGDamage(DamageColumns, Historized, Base):
    __tablename__ = "wg_damage"
    # The photo bytes stay out of the JSONB snapshot; photo_name shows a replacement.
    __history_exclude__ = {"photo_data"}

    wg_id: Mapped[int] = mapped_column(ForeignKey("wg.id"), nullable=False, index=True)
    line: Mapped[WGDamageLine] = mapped_column(SAEnum(WGDamageLine), nullable=False)
    size: Mapped[Optional[DamageSize]] = mapped_column(SAEnum(DamageSize), nullable=True)
