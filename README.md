# Самоотчет на водомер към ВиК Перник от Home Assistant

## 1. Какво е това

Подаваш показанието на водомера към ВиК Перник направо от Home Assistant.
Не е нужно да влизаш в сайта и да пълниш формата всеки месец.
Какво е отговорил сайтът, виждаш в една карта на таблото си.

## 2. Как изглежда

<!-- Снимката на картата се добавя допълнително в docs/images/card.png. Докато я няма, тук няма да се вижда картинка. -->
![Картата](docs/images/card.png)

## 3. Как се ползва (всеки месец)

1. Отвори таблото (dashboard) с картата.
2. Натисни плочката **Изпрати показание**.
3. В полето **Показание** напиши числото от водомера. Само черните цифри, без червените (десетичните).
4. Натисни **Run**.
5. Затвори прозореца.
6. Под плочките виждаш резултата:

| Знак | Какво значи | Какво правиш |
|---|---|---|
| ✅ | Сайтът потвърди, че показанието е прието. | Нищо. Готово е. |
| ⚠️ | Сайтът не е отговорил. Не се знае дали е прието. | Провери ръчно на сайта на ВиК. |
| ❌ | Показанието вероятно не е прието. | Провери ръчно на сайта на ВиК, преди да пратиш пак. |

Ако числото е невалидно или е по-малко от последното изпратено, картата не се променя.
Тогава HA показва известие (иконата с камбанка в страничното меню).

**Кога се подава?** Когато ВиК приема показания. Провери графика на сайта на ВиК или на сметката си.
Показанията се обработват в работни дни от 8:00 до 16:30.

## 4. Какво ти трябва

- Home Assistant, който работи при теб.
- Add-on **File editor** или **Studio Code Server**. С него редактираш файловете `configuration.yaml` и `secrets.yaml`.
- Последната ти сметка от ВиК. От нея ти трябват:
  - абонатен номер,
  - номер на партида.
  Ако не ги намираш на сметката, питай във ВиК.
- Още две лични данни: ЕГН (или ЕИК за фирма) и телефон. Тях знаеш сам.

## 5. Инсталация стъпка по стъпка

Всичко е на английски, както е в HA. Ако интерфейсът ти е на български, имената може да са преведени.

### Стъпка 1. Helper за последното показание

Това е числото, което HA помни. Скриптът не ти позволява да пратиш по-малко от него.

1. Отвори **Settings → Devices & services → Helpers**.
2. Натисни **+ Create helper** и избери **Number**.
3. Попълни точно така:
   - **Name:** `vik last reading`
   - **Icon:** `mdi:water`
   - **Minimum value:** `0`
   - **Maximum value:** `99999999`
   - **Display mode:** `Input field`
   - **Step size:** `1`
4. Натисни **Create**.

Име `vik last reading` прави entity_id `input_number.vik_last_reading`. Това име трябва да е точно такова.

Как проверяваш: в списъка на Helpers отвори новия helper → зъбното колелце → **Entity ID**. Трябва да пише `input_number.vik_last_reading`.

### Стъпка 2. Helper за резултата

Това е текстът, който картата показва.

1. В **Settings → Devices & services → Helpers** натисни **+ Create helper** и избери **Text**.
2. Попълни точно така:
   - **Name:** `vik last result`
   - **Icon:** `mdi:message-text`
   - **Minimum length:** `0`
   - **Maximum length:** `255`
   - **Display mode:** `Text`
3. Натисни **Create**.

Как проверяваш: Entity ID трябва да е `input_text.vik_last_result`.

### Стъпка 3. rest_command в configuration.yaml

`rest_command` е „бутонът“, с който HA праща данните към сайта.

1. Отвори **File editor** (или **Studio Code Server**) и файла `configuration.yaml`.
2. Ето какво трябва да добавиш:

```yaml
rest_command:
  vik_self_report:
    url: "https://vik-pernik.eu/client-self-report/"
    method: post
    content_type: "application/x-www-form-urlencoded"
    timeout: 20
    payload: !secret vik_payload
```

3. Намери ред `rest_command:` във файла и виж кой от трите случая е твоят:
   - **Няма такъв ред.** Добави целия блок най-долу във файла.
   - **Има такъв ред.** Не добавяй втори! Копирай само частта от `  vik_self_report:` надолу и я сложи под съществуващия `rest_command:`, със същото отстъпване.
   - **Пише `rest_command: !include ...`.** Добави частта от `vik_self_report:` надолу (без отстъпа от 2 интервала) във файла, който е посочен след `!include`.
4. Запази файла.

Отстъпите са важни. Не ги променяй. Не пипай `payload: !secret vik_payload`. Самите данни влизат в следващата стъпка.

### Стъпка 4. secrets.yaml и vik_payload

Тук са личните ти данни. Те стоят само в този файл на твоя HA.

1. Отвори `secrets.yaml` във File editor. Ако няма такъв файл, създай го до `configuration.yaml`.
2. Ще добавиш един ред `vik_payload:`. Първо го направи в **Developer tools**, после го копираш.

**Как се прави редът.** Данните трябва да се напишат „в код“, който сайтът разбира (кирилицата става на `%D0%98...`, а `@` става на `%40`). HA го прави вместо теб. Не ползвай онлайн сайтове за това. Там ще пишеш ЕГН-то си на чужд сайт.

1. Отвори **Developer tools → Template**.
2. Изтрий всичко в лявото поле.
3. За проба напиши `{{ 'Иван Иванов' | urlencode }}`. В дясното поле трябва да се появи `%D0%98%D0%B2%D0%B0%D0%BD%20%D0%98%D0%B2%D0%B0%D0%BD%D0%BE%D0%B2`. Така проверяваш, че HA може да го прави. Ако виждаш грешка, иди на „Ако пише грешка за `urlencode`“ по-долу.
4. Изтрий пробата и постави този шаблон:

```jinja
{% set kod_klient = "0000000" %}
{% set egn = "0000000000" %}
{% set partida = "0000000" %}
{% set ime = "Иван Иванов" %}
{% set mail = "user@example.com" %}
{% set telefon = "359888000000" %}
{{ "actPID=07F961A429&custId=" ~ kod_klient ~ "&custUid=" ~ egn ~ "&servPID=" ~ partida ~ "&custName=" ~ (ime | urlencode) ~ "&custStats={{ reading | int }}&custMail=" ~ (mail | urlencode) ~ "&custPhone=" ~ telefon ~ "&submit=%D0%98%D0%B7%D0%BF%D1%80%D0%B0%D1%82%D0%B8" }}
```

5. Смени шестте стойности в началото със своите:

| Ред | Какво пишеш |
|---|---|
| `kod_klient` | абонатен номер |
| `egn` | ЕГН (или ЕИК за фирма) |
| `partida` | номер на партида |
| `ime` | име и фамилия, на кирилица, напр. `Иван Иванов` |
| `mail` | имейл, напр. `user@example.com` |
| `telefon` | само цифри, 9–13, без `+`, интервали и тирета, напр. `359888000000` |

   Пази кавичките `"..."` около всяка стойност.
6. В дясното поле се появява един дълъг ред. Копирай го целия.
7. Във `secrets.yaml` добави ред в този вид (кавичките `"` са важни):

```yaml
vik_payload: "тук поставяш копирания ред"
```

8. Запази `secrets.yaml`.
9. Върни се в Developer tools → Template и **изтрий всичко** от лявото поле. Редакторът може да запомни написаното в браузъра ти.

Какво значи всяко поле:

- `actPID` – служебен код на формата. Не го пипай.
- `custId` – твоят абонатен номер.
- `custUid` – твоето ЕГН (или ЕИК).
- `servPID` – номерът на партидата.
- `custName` – име и фамилия.
- `custStats` – показанието. Скриптът го попълва сам от `{{ reading | int }}`. Не го пипай.
- `custMail` – имейлът ти.
- `custPhone` – телефонът ти.
- `submit` – бутонът „Изпрати“ от формата. Не го пипай.

Как проверяваш: в дясното поле на Template няма червено съобщение за грешка и всичко е на един ред.

**Ако пише грешка за `urlencode`.** Това значи, че твоята версия на HA няма този филтър. Тогава ползваш браузъра си, без интернет сайт:

1. Натисни `F12` и отвори раздела **Console**. Ако Chrome не ти позволява да постависш, първо напиши `allow pasting` и натисни Enter.
2. Постави този ред, смени шестте стойности в началото със своите и натисни Enter:

```javascript
const kod_klient="0000000", egn="0000000000", partida="0000000", ime="Иван Иванов", mail="user@example.com", telefon="359888000000"; "actPID=07F961A429&custId="+kod_klient+"&custUid="+egn+"&servPID="+partida+"&custName="+encodeURIComponent(ime)+"&custStats={{ reading | int }}&custMail="+encodeURIComponent(mail)+"&custPhone="+telefon+"&submit=%D0%98%D0%B7%D0%BF%D1%80%D0%B0%D1%82%D0%B8"
```

3. Конзолата изписва целия ред. Копирай го (без външните кавички) и го постави във `secrets.yaml`, както в точка 7 по-горе.

### Стъпка 5. Проверка и рестарт

1. Ако в точка 3 не виждаш бутона **Check configuration**, натисни името си долу вляво (профила) и включи **Advanced mode**. После се върни тук.
2. Отвори **Developer tools → YAML**.
3. Натисни **Check configuration**. Трябва да видиш съобщение, че конфигурацията е валидна.
4. Ако има грешка, прочети я, оправи файла и опитай пак.
5. Когато е наред, натисни **Restart** и избери **Restart Home Assistant**. Рестартът отнема няколко минути.

Рестарт можеш да пуснеш и от **Settings → System**: натисни **⋮** горе вдясно и избери **Restart Home Assistant**.

### Стъпка 6. Скриптът

1. Отвори **Settings → Automations & scenes → Scripts**.
2. Натисни **+ Create script** и избери **Create new script**.
3. Горе вдясно натисни трите точки **⋮** и избери **Edit in YAML**.
4. Изтрий всичко и постави това:

```yaml
alias: ВиК Перник - самоотчет на водомер
icon: mdi:water-pump
mode: single
fields:
  reading:
    name: Показание
    description: Цяло число, не по-малко от последното изпратено
    required: true
    selector:
      number:
        min: 0
        max: 99999999
        step: 1
        mode: box
sequence:
  - if:
      - condition: template
        value_template: >-
          {% set r = reading | float(-1) %}
          {{ r < 0 or r > 99999999 or r != (r | int) }}
    then:
      - action: persistent_notification.create
        data:
          title: ВиК Перник
          message: "Невалидно показание: {{ reading }}. Трябва да е цяло число от 0 до 99999999."
      - stop: "Невалидно показание"
        error: true
  - if:
      - condition: template
        value_template: >-
          {{ not is_number(states('input_number.vik_last_reading'))
          or (reading | int) < (states('input_number.vik_last_reading') | int(0)) }}
    then:
      - action: persistent_notification.create
        data:
          title: ВиК Перник
          message: >-
            Показанието {{ reading | int }} е по-малко от последното изпратено
            ({{ states('input_number.vik_last_reading') }}) или helper-ът
            няма числова стойност.
      - stop: "Показанието е по-малко от последното изпратено"
        error: true
  - action: rest_command.vik_self_report
    data:
      reading: "{{ reading | int }}"
    response_variable: resp
    continue_on_error: true
  - if:
      - condition: template
        value_template: "{{ resp is not defined }}"
    then:
      - action: persistent_notification.create
        data:
          title: ВиК Перник
          message: >-
            Няма отговор от сайта за показание {{ reading | int }}.
            Проверете ръчно дали е прието.
      - action: input_text.set_value
        target:
          entity_id: input_text.vik_last_result
        data:
          value: >-
            {{ ('⚠️ Няма отговор от сайта за показание ' ~ (reading | int)
            ~ '. Провери ръчно дали е прието.')[:255] }}
      - stop: "Няма отговор от сайта"
        error: true
  # Сайтът връща HTTP 200 и цялата HTML страница; успехът се познава по текста.
  # Как изглежда грешка не е известно, затова всичко без текста е неуспех.
  - variables:
      ok: >-
        {{ resp.status | int(0) in range(200, 300)
        and 'успешно изпратени' in (resp.content | string) }}
      sentence: >-
        {{ (resp.content | string
        | regex_findall('Благодарим![^<]*?показание на водомер: *[0-9]+[.]')
        | first) | default('', true) }}
  - if:
      - condition: template
        value_template: "{{ ok }}"
    then:
      - action: input_number.set_value
        target:
          entity_id: input_number.vik_last_reading
        data:
          value: "{{ reading | int }}"
      - action: persistent_notification.create
        data:
          title: ВиК Перник
          message: >-
            {{ sentence if sentence
            else 'Показание ' ~ (reading | int) ~ ' - сайтът потвърди, че данните са изпратени успешно.' }}
      - action: input_text.set_value
        target:
          entity_id: input_text.vik_last_result
        data:
          value: >-
            {{ ('✅ ' ~ (sentence if sentence
            else 'Показание ' ~ (reading | int) ~ ' - сайтът потвърди, че данните са изпратени успешно.'))[:255] }}
    else:
      - action: persistent_notification.create
        data:
          title: ВиК Перник
          message: >-
            Отчетът за показание {{ reading | int }} ВЕРОЯТНО НЕ Е ПРИЕТ
            (HTTP статус {{ resp.status }}). Проверете ръчно на
            https://vik-pernik.eu/client-self-report/ преди да изпратите отново.
      - action: input_text.set_value
        target:
          entity_id: input_text.vik_last_result
        data:
          value: >-
            {{ ('❌ Отчетът за ' ~ (reading | int) ~ ' ВЕРОЯТНО НЕ Е ПРИЕТ (HTTP ' ~ resp.status
            ~ '). Провери ръчно на сайта на ВиК.')[:255] }}
```

5. Натисни **Save**. Ако HA те пита за име, остави предложеното.
6. Провери името на скрипта. То трябва да е `script.vik_self_report`:
   - Отвори скрипта → **⋮** → **Settings**, или
   - отвори **Settings → Devices & services → Entities**, потърси „самоотчет“ и натисни скрипта → зъбното колелце.
7. Entity ID ще е различно, защото името на скрипта е на кирилица. Смени го на `script.vik_self_report`. Картата търси точно това име.

Как проверяваш: скриптът е в списъка на Scripts. Не го пускай още.

### Стъпка 7. Картата

1. Отвори таблото, на което искаш картата.
2. Натисни иконата с молива (или **⋮ → Edit dashboard**).
3. Натисни **+ Add card**.
4. Долу в списъка избери **Manual**.
5. Изтрий всичко в полето и постави това:

```yaml
# Карта за dashboard-а (Edit dashboard -> Add card -> Manual). Показва последното
# показание, бутон за скрипта и резултата от последния отчет.
type: vertical-stack
cards:
  - type: tile
    entity: input_number.vik_last_reading
    name: Последно показание
    icon: mdi:water
  - type: tile
    entity: script.vik_self_report
    name: Изпрати показание
    tap_action:
      action: more-info
  - type: markdown
    content: >-
      {% if is_state('script.vik_self_report', 'on') %}
      ⏳ Изпраща се…
      {% else %}
      {{ states('input_text.vik_last_result') }}
      {% endif %}
  - type: history-graph
    title: История на показанията
    hours_to_show: 720
    entities:
      - entity: input_number.vik_last_reading
```

6. Натисни **Save**, после **Done**.

Как проверяваш: на таблото се вижда картата с „Последно показание“, плочка „Изпрати показание“ и история.

## 6. Първото подаване

Първото подаване прави ти, на ръка. Никой друг не го прави вместо теб.

1. Прочети внимателно числото от водомера. Реално се праща към ВиК.
2. Подай показанието, както е в раздел 3.
3. Изчакай няколко секунди. Докато се изпраща, картата пише „⏳ Изпраща се…“.
4. **Успех изглежда така:** картата показва ✅ и изречение от сайта „Благодарим! Данните бяха успешно изпратени за партида … с показание на водомер: …“. „Последно показание“ се сменя на ново число.

**Ако е ❌ или ⚠️:**

- Не пращай веднага пак. Може показанието да е прието.
- Провери ръчно на https://vik-pernik.eu/client-self-report/ или се обади във ВиК.
- Ако не е прието, виж раздел 7.

## 7. Често срещани проблеми

**„Secret vik_payload not defined“**
В `secrets.yaml` няма ред `vik_payload:` или е написан грешно. Провери името и двоеточието. Ако редът е нов, направи **Check configuration** и рестарт.

**Пише ❌**
Сайтът не е потвърдил показанието. Провери ръчно на сайта дали е прието. Ако не е, най-честите причини са грешка в данните във `vik_payload` (абонатен номер, партида, ЕГН) или че сайтът е променил формата (виж по-долу).

**Нищо не се случва**
- Проверявай известията (камбанката) – може да пише, че числото е невалидно или по-малко от последното.
- Провери дали скриптът се казва `script.vik_self_report`, а helper-ите `input_number.vik_last_reading` и `input_text.vik_last_result`.
- Ако картата показва „Entity not found“, някое име не е правилно.
- Може да няма рестарт след промяната в `configuration.yaml`.

**Сайтът е променил формата (`actPID`)**
Във формата има скрито служебно число `actPID`. Досега не се е сменяло. Ако е сменено, заявките спират да минават. Какво се прави, е описано в [docs/TECHNICAL.md](docs/TECHNICAL.md). Добре е да поискаш помощ от човек с технически познания.

## 8. Поверителност

- Личните ти данни стоят само в `secrets.yaml` в твоя HA.
- Не се пращат никъде другаде освен към сайта на ВиК.
- **Никога не споделяй `secrets.yaml`.**
- Не споделяй и лога и trace-овете на скрипта, без да ги прегледаш. Номерът на партидата може да се вижда в тях.
- Ако показваш настройките си на някого за помощ, първо махни `vik_payload`.

## 9. За технически хора

Как работи формата, `actPID`, тестове, `yamllint` и структурата на repo-то: [docs/TECHNICAL.md](docs/TECHNICAL.md).
