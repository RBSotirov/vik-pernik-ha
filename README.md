# Самоотчет на водомер към ВиК Перник от Home Assistant

Скрипт в HA, който подава показание през формата на
https://vik-pernik.eu/client-self-report/ (POST, `application/x-www-form-urlencoded`).
Показанието се въвежда ръчно като поле на скрипта.

## Къде отива всеки файл

| Файл в repo | Къде в HA |
|---|---|
| `ha/rest_command.yaml` | `rest_command: !include rest_command.yaml` в `configuration.yaml` |
| `ha/input_number.yaml` | `input_number: !include input_number.yaml` |
| `ha/scripts.yaml` | `script: !include scripts.yaml` (или съдържанието му в съществуващия скрипт файл) |
| `ha/secrets.yaml.example` | редът `vik_payload` се копира в `secrets.yaml` на HA с реалните данни |

`secrets.yaml` е в `.gitignore`; в repo-то няма лични данни.

## Как се пуска

1. Добавете съдържанието на файловете към съществуващите (**не презаписвайте** наличните `scripts.yaml`, `secrets.yaml`, `input_number:` и `rest_command:` — дублиран ключ в `configuration.yaml` е грешка, а презаписаният `scripts.yaml` губи скриптовете, създадени през UI). Алтернатива: един HA package (`homeassistant: packages: !include_dir_named packages`) с трите блока в нов файл. Попълнете `vik_payload` в `secrets.yaml` (url-encode на кирилица и `@` — виж коментарите в примера).
2. Проверете конфигурацията и рестартирайте HA.
3. Стартирайте `script.vik_self_report` с поле `reading`.

Скриптът отказва (с известие) показание, което не е цяло число ≥ 0 или е по-малко от
`input_number.vik_last_reading` (или helper-ът няма числова стойност). Горната граница е 99999999. При липса на отговор (timeout) се показва известие да се провери ръчно. При HTTP статус 2xx записва показанието в helper-а.
Накрая показва persistent notification с показанието и статуса.

Първото реално изпращане се прави ръчно от HA, не от агент или тест.

## Тестове

```
pip install -r requirements-dev.txt
python -m unittest discover tests
yamllint .
```

Тестовете рендират шаблона с фиктивни данни и пращат POST само към локален mock сървър.

## Ограничения

- `actPID` е хардкоднат (`07F961A429`). **Ако заявките спрат да минават, първо проверете дали не са сменили `actPID`** във формата.
- Валидацията на сайта е само в браузъра; валидираме в скрипта.
- TODO: какво връща сайтът при успех/грешка е неизвестно. HTTP 200 вероятно идва и при грешка; проверка по текста на отговора се добавя след първото реално изпращане.
- `rest_command` вероятно записва целия payload (с ЕГН) в `home-assistant.log` при HTTP статус >= 400 (не е проверено); не споделяйте лога без да го прегледате.
- TODO: след първия опит проверете в trace-а на скрипта дали се пази `resp.content`. Ако сайтът ехо-ва данните, ЕГН може да се покаже там.
