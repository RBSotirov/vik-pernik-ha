# vik-pernik-ha

Home Assistant конфигурация за самоотчет на водомер към ВиК Перник
(https://vik-pernik.eu/client-self-report/). Пълното задание е в `TASK.md`.

## Структура
- `ha/` – файловете, които се копират ръчно в HA (rest_command, scripts, input_number,
  secrets.yaml.example)
- `tests/` – тестове без мрежа
- `README.md` – инструкции на български за обикновени потребители
- `docs/TECHNICAL.md` – техническа документация; `docs/images/` – снимки за README

## Команди
```bash
pip install -r requirements-dev.txt
python -m unittest discover tests
yamllint .
```
И двете трябва да минават преди всеки commit.

## Твърди правила
- **Никакви реални заявки към vik-pernik.eu.** Нито в тестове, нито „за проба“.
  Само mock или локален HTTP сървър.
- **Никакви лични данни в repo-то**: ЕГН, абонатен номер, партида, имейл, телефон, име.
  Само фиктивни стойности в `secrets.yaml.example`. `secrets.yaml` никога не се commit-ва.
- **Агентите не пипат живия Home Assistant** (VM 192.168.0.19). Резултатът са файлове
  в repo-то, копирането в HA и първото реално изпращане ги правя аз.
- Не пиши файлове извън checkout-а.

## Конвенции
- HA YAML с модерен синтаксис: `action:`, не `service:`
- Целият payload на rest_command е в `secrets.yaml` (`payload: !secret vik_payload`),
  за да не изтичат лични данни в trace-овете на скриптовете
- `actPID` е хардкоднат, защото HA не може лесно да направи GET→parse→POST
- Документацията и коментарите са на български, техническите термини на английски
