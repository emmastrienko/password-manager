# Зображення для демонстраційних даних

Команда `python -m src.cli seed` завантажує ці файли як логотипи джерел і фото користувачів, через ті самі сервіси, що й інтерфейс. Повторний запуск додає зображення лише тим записам, у яких їх ще немає.

Файли збережено в репозиторії, щоб seed працював без доступу до інтернету й давав однаковий результат.

## Логотипи (`logos/`)

PNG-версії логотипів із Wikimedia Commons (ширина 256 px). Логотипи належать їхнім власникам і використовуються лише як демонстраційні дані.

| Файл | Джерело |
|---|---|
| `google-workspace.png` | https://commons.wikimedia.org/wiki/File:Google_%22G%22_logo.svg |
| `facebook.png` | https://commons.wikimedia.org/wiki/File:2023_Facebook_icon.svg |
| `instagram.png` | https://commons.wikimedia.org/wiki/File:Instagram_logo_2016.svg |
| `linkedin.png` | https://commons.wikimedia.org/wiki/File:LinkedIn_icon.svg |
| `nova-poshta.png` | https://commons.wikimedia.org/wiki/File:Nova_Poshta_2014_logo.svg (лише емблема, обрізана до квадрата) |

Джерело «Хостинг» навмисно лишається без логотипа: так видно, як виглядає запасний варіант із першою літерою назви.

## Фото (`photos/`)

Портрети-заглушки з [randomuser.me](https://randomuser.me/) (`https://randomuser.me/api/portraits/…`, 128×128). Файл називається за логіном користувача. Тарас Лисенко та Катерина Руденко навмисно без фото: так видно ініціали замість фото.
