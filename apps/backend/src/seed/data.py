"""Demo records for local development and manual testing. Not used in production."""

from dataclasses import dataclass
from pathlib import Path

from src.users.constants import UserRole, UserStatus

# Shared by every demo account so testers can sign in as anyone.
DEMO_PASSWORD = "demo-password-2026"

# Logos and photos for the demo records; where each file comes from is in assets/README.md.
# A user's photo is `photos/<login>.jpg`; users without one show their initials.
ASSETS_DIR = Path(__file__).parent / "assets"


@dataclass(frozen=True, slots=True)
class DemoUser:
    login: str
    full_name: str
    phone: str | None = None
    role: UserRole = UserRole.USER
    status: UserStatus = UserStatus.ACTIVE
    must_change_password: bool = False


DEMO_USERS: tuple[DemoUser, ...] = (
    DemoUser("demo.admin", "Олена Коваленко", "+380671234501", role=UserRole.ADMIN),
    DemoUser("andrii.melnyk", "Андрій Мельник", "+380671234502", role=UserRole.ADMIN),
    DemoUser("ivan.petrenko", "Іван Петренко", "+380501112233"),
    DemoUser("mariia.shevchenko", "Марія Шевченко", "+380931234504"),
    DemoUser("oleh.bondarenko", "Олег Бондаренко", "+380661234505"),
    DemoUser("sofiia.tkachenko", "Софія Ткаченко"),
    DemoUser("dmytro.kravchenko", "Дмитро Кравченко", "+380971234507"),
    DemoUser("yuliia.oliinyk", "Юлія Олійник", "+380631234508"),
    DemoUser("taras.lysenko", "Тарас Лисенко", "+380501234509"),
    DemoUser("nataliia.moroz", "Наталія Мороз", "+380681234510", must_change_password=True),
    DemoUser("serhii.savchenko", "Сергій Савченко", "+380951234511", status=UserStatus.BLOCKED),
    DemoUser("kateryna.rudenko", "Катерина Руденко", status=UserStatus.BLOCKED),
    DemoUser("viktor.polishchuk", "Віктор Поліщук", "+380731234513", status=UserStatus.OFFBOARDED),
)


@dataclass(frozen=True, slots=True)
class DemoCredential:
    login: str
    comment: str | None = None


@dataclass(frozen=True, slots=True)
class DemoSource:
    name: str
    url: str
    credentials: tuple[DemoCredential, ...]
    password_policy: dict[str, object] | None = None
    logo: str | None = None  # file in assets/logos/; without one the first letter is shown


DEMO_SOURCES: tuple[DemoSource, ...] = (
    DemoSource(
        "Google Workspace",
        "https://workspace.google.com",
        (
            DemoCredential(
                "office@demo-company.ua", "<p>Резервні коди: <strong>у сейфі</strong></p>"
            ),
            DemoCredential("sales@demo-company.ua"),
            DemoCredential("support@demo-company.ua"),
        ),
        logo="google-workspace.png",
    ),
    DemoSource(
        "Facebook",
        "https://facebook.com",
        (
            DemoCredential(
                "smm@demo-company.ua", "<p>Адмін сторінки компанії та рекламного кабінету</p>"
            ),
            DemoCredential("ads@demo-company.ua"),
        ),
        logo="facebook.png",
    ),
    DemoSource(
        "Instagram",
        "https://instagram.com",
        (DemoCredential("demo.company.ua"),),
        password_policy={"length": 16, "symbols": False},
        logo="instagram.png",
    ),
    DemoSource(
        "LinkedIn",
        "https://linkedin.com",
        (DemoCredential("hr@demo-company.ua"),),
        logo="linkedin.png",
    ),
    DemoSource(
        "Нова пошта Бізнес",
        "https://business.novaposhta.ua",
        (
            DemoCredential(
                "logistics@demo-company.ua",
                "<ul><li>Договір № 2026/14</li><li>API-ключ — у розробників</li></ul>",
            ),
            DemoCredential("warehouse@demo-company.ua"),
        ),
        password_policy={"length": 14, "symbols": False, "exclude_ambiguous": True},
        logo="nova-poshta.png",
    ),
    DemoSource(
        "Хостинг",
        "https://hosting.example.com",
        (DemoCredential("root"), DemoCredential("deploy")),
        password_policy={"length": 32},
    ),
)


# (source name, credential login): a demo password, by its natural key.
CredentialKey = tuple[str, str]


@dataclass(frozen=True, slots=True)
class DemoClient:
    full_name: str
    phone: str | None
    credentials: tuple[CredentialKey, ...]


@dataclass(frozen=True, slots=True)
class DemoGrant:
    login: str
    credentials: tuple[CredentialKey, ...] = ()
    clients: tuple[str, ...] = ()


DEMO_CLIENTS: tuple[DemoClient, ...] = (
    DemoClient(
        "ТОВ «Сонячна ферма»",
        "+380442001010",
        (("Facebook", "smm@demo-company.ua"), ("Instagram", "demo.company.ua")),
    ),
    DemoClient(
        "ФОП Литвиненко",
        "+380672003030",
        (
            ("Нова пошта Бізнес", "logistics@demo-company.ua"),
            ("Нова пошта Бізнес", "warehouse@demo-company.ua"),
        ),
    ),
    DemoClient("Агенція «Пікселі»", None, (("Хостинг", "deploy"),)),
)

# Ivan sees the Facebook account both directly and through a client: the user page
# shows both paths, and revoking one keeps the other.
DEMO_GRANTS: tuple[DemoGrant, ...] = (
    DemoGrant(
        "ivan.petrenko",
        credentials=(
            ("Google Workspace", "office@demo-company.ua"),
            ("Facebook", "smm@demo-company.ua"),
        ),
        clients=("ТОВ «Сонячна ферма»",),
    ),
    DemoGrant(
        "mariia.shevchenko",
        credentials=(
            ("Google Workspace", "sales@demo-company.ua"),
            ("LinkedIn", "hr@demo-company.ua"),
        ),
    ),
    DemoGrant("oleh.bondarenko", clients=("ФОП Литвиненко", "Агенція «Пікселі»")),
)
