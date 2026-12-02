from enum import Enum


# FreeIPA org group names an AG-Abfrage is keyed on (ag_name): ag./gr./in. + a
# lowercase name (FreeIPA lowercases group names).
AG_NAME_PATTERN = r"^(ag|gr|in)\.[a-z0-9][a-z0-9._-]*$"


class AGStatus(Enum):
    ZU_AKTIV = "ZU_AKTIV"
    AKTIV = "AKTIV"
    NICHT_AUSREICHEND = "NICHT_AUSREICHEND"
    IM_GESPRAECH = "IM_GESPRAECH"
    INAKTIV = "INAKTIV"


class AGHealth(Enum):
    GESUND = "GESUND"
    KERNAUFGABEN = "KERNAUFGABEN"
    KRITISCH = "KRITISCH"
    TOT = "TOT"


class ChangeSource(Enum):
    HUMAN = "HUMAN"
    SERVICE = "SERVICE"


class EnrollmentType(Enum):
    STUDY = "STUDY"
    APPRENTICESHIP = "APPRENTICESHIP"
    SCHUELER = "SCHUELER"
    FSJ = "FSJ"


class NoteSourceGroup(str, Enum):
    mietverwaltung = "mietverwaltung"
    clustersprechende = "clustersprechende"
    belegung = "belegung"  # shared thread on room assignments (Mietverwaltung + Belegium)


class NoteSubjectType(str, Enum):
    tenant = "tenant"
    cluster = "cluster"
    wg = "wg"
    room_assignment = "room_assignment"


class DamageSize(str, Enum):
    LT1 = "LT1"   # < 1 cm
    MID = "MID"   # 1–5 cm
    GT = "GT"     # > 5 cm


class RoomDamageLine(str, Enum):
    BODEN_FLECKEN = "BODEN_FLECKEN"
    BODEN_LOECHER = "BODEN_LOECHER"
    FUSSLEISTE_FLECKEN = "FUSSLEISTE_FLECKEN"
    WAND_FLECKEN = "WAND_FLECKEN"
    WAND_LOECHER = "WAND_LOECHER"
    WAND_KLEBER = "WAND_KLEBER"
    TUER_FLECKEN = "TUER_FLECKEN"
    TUER_LOECHER = "TUER_LOECHER"
    FENSTER_RAHMEN_FLECKEN = "FENSTER_RAHMEN_FLECKEN"
    FENSTER_BANK_FLECKEN = "FENSTER_BANK_FLECKEN"
    FENSTER_KLEBER = "FENSTER_KLEBER"
    BETT_FLECKEN = "BETT_FLECKEN"
    BETT_LOECHER = "BETT_LOECHER"
    MATRATZE_FLECKEN = "MATRATZE_FLECKEN"
    SCHREIBTISCH_FLECKEN = "SCHREIBTISCH_FLECKEN"
    SCHREIBTISCH_LOECHER = "SCHREIBTISCH_LOECHER"
    SCHRANK_FLECKEN = "SCHRANK_FLECKEN"
    SCHRANK_LOECHER = "SCHRANK_LOECHER"
    SONSTIGES = "SONSTIGES"


class WGDamageLine(str, Enum):
    BAD_FLECK = "BAD_FLECK"
    BAD_LOCH = "BAD_LOCH"
    BAD_KLEBER = "BAD_KLEBER"
    BAD_SONSTIGES = "BAD_SONSTIGES"
    KUECHE_FLECK = "KUECHE_FLECK"
    KUECHE_LOCH = "KUECHE_LOCH"
    KUECHE_KLEBER = "KUECHE_KLEBER"
    KUECHE_SONSTIGES = "KUECHE_SONSTIGES"
    GEMEINSCHAFT_FLECK = "GEMEINSCHAFT_FLECK"
    GEMEINSCHAFT_LOCH = "GEMEINSCHAFT_LOCH"
    GEMEINSCHAFT_KLEBER = "GEMEINSCHAFT_KLEBER"
    GEMEINSCHAFT_SONSTIGES = "GEMEINSCHAFT_SONSTIGES"


class ImpersonationAction(str, Enum):
    START = "START"
    STOP = "STOP"


class ConfidentialityClearanceAction(str, Enum):
    GRANT = "GRANT"
    REGRANT = "REGRANT"
    REVOKE = "REVOKE"


class AGMembershipAction(str, Enum):
    JOIN = "JOIN"
    LEAVE = "LEAVE"


class SessionEndReason(str, Enum):
    LOGOUT = "LOGOUT"    # the user logged out
    REVOKED = "REVOKED"  # an admin ended it (one device, one user, or everyone)
    EXPIRED = "EXPIRED"  # timed out; found by CArtei's purge_sessions
