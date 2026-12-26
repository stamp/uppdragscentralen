<p align="center"><img src="assets/logo.svg" alt="Uppdragscentralen" width="480"></p>

[![CI](https://github.com/stamp/uppdragscentralen/actions/workflows/ci.yml/badge.svg)](https://github.com/stamp/uppdragscentralen/actions/workflows/ci.yml)
[![Validera](https://github.com/stamp/uppdragscentralen/actions/workflows/validate.yml/badge.svg)](https://github.com/stamp/uppdragscentralen/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)

# Uppdragscentralen

Barnens uppdrag och veckopeng i Home Assistant. Automationer skapar uppdrag ("diskmaskinen är klar"), barnen får en notis med knappen **Jag tar det!**, första barnet som trycker får uppdraget, och poängen går in på saldot när en sensor eller en förälder godkänt. Föräldrarna betalar ut när det är dags.

Barnens vy heter **Rymdbasen** och ligger som en egen panel i sidomenyn (raket, nivåer, mål, familjens gemensamma mål). Föräldrar får en egen vy för godkännande, utbetalning, nya uppdrag och mål.

> **Status: version 0.1.** Spelmotorn och integrationen har automatiska tester (enhetstester plus tester mot riktig Home Assistant-kärna), och panelen är renderad med testdata. Integrationen är ännu inte provkörd i en riktig installation med mobilnotiser, så räkna med att något behöver justeras. Kolla Inställningar > System > Loggar om något inte startar.

## Installera

### Med HACS (rekommenderas)

[![Öppna i HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=stamp&repository=uppdragscentralen&category=integration)

1. HACS > tre prickar uppe till höger > **Anpassade databaser** > lägg till `https://github.com/stamp/uppdragscentralen` med typ **Integration**.
2. Sök efter **Uppdragscentralen** i HACS, ladda ner och starta om Home Assistant.
3. Inställningar > Enheter & tjänster > Lägg till integration > **Uppdragscentralen**.

Egen ikon och logotyp följer med integrationen. Home Assistant visar dem från version 2026.3, äldre versioner visar standardikonen men allt fungerar likadant.

### Manuellt

1. Kopiera mappen `custom_components/uppdrag` till `/config/custom_components/uppdrag` i Home Assistant.
2. Starta om Home Assistant.
3. Inställningar > Enheter & tjänster > Lägg till integration > **Uppdragscentralen**.

### Inställningar

Tryck **Konfigurera** på integrationen och välj:
   - **Barn**: Home Assistant-användare. Varje barn behöver ett eget, icke-admin-konto och HA-appen inloggad på sin mobil för att få notiser.
   - **Föräldrar**: spelar på samma villkor som barnen (tar uppdrag, samlar poäng, nivåer, mål och notiser) och kan dessutom godkänna, betala ut och skapa uppdrag. Administratörer räknas alltid som föräldrar, men spelar bara om de också är valda här. Den som är vald under båda räknas som förälder.
   - Tysta timmar (inga notiser om nya uppdrag) och max antal notiser per barn och dag.
Öppna **Uppdrag** i sidomenyn, och sätt mål under Föräldravy.

Barn som inte ska ha tillgång till resten av HA: ge deras användare inga adminrättigheter och dölj andra paneler i användarens profil.

## Dashboardkort

Uppdragen kan ligga på en vanlig dashboard, till exempel som startsida i appen, bredvid lampor och andra kort. Kortet laddas automatiskt när integrationen är installerad, så du behöver inte lägga till någon resurs. Ladda om sidan (eller appen) efter uppdateringen.

Lägg till kortet i dashboardens redigeringsläge: **Lägg till kort > Uppdragscentralen**. Alternativen ställer du in i kortets editor, eller i YAML:

```yaml
type: custom:uppdrag-card
```

Kortet visar spelarvyn (uppdrag, poäng, mål) för alla som är med i spelet, och föräldrar får dessutom listan över uppdrag som väntar på godkännande direkt i kortet. Tryck på **Öppna hela Rymdbasen** för panelen med allt.

| Alternativ | Standard | Vad |
|---|---|---|
| `view` | `auto` | `auto`, `kid` eller `parent` |
| `max_rows` | `3` | Antal extra uppdrag under det huvudsakliga |
| `show_goal` | `true` | Visa målraketen |
| `title` | | Valfri rubrik ovanför kortet |

Exempel på en startsida i en sektionsvy: lägg uppdragskortet överst och därefter vanliga kort, t.ex. ett `light`-kort eller en rad med knappar för rummets lampor.

## Statistik

Fliken **Statistik** i panelen, och kortet `custom:uppdrag-stats-card` på en dashboard, visar hur uppdragen går: hur lång tid varje uppdrag tar (snitt, snabbast och vem som var snabbast), hur snabbt de tas, vem som gör vad, favoriter, vilka veckodagar det går bäst och de senaste åtta veckorna.

- Alla spelare ser bara sin egen statistik. Föräldrar ser allt och kan filtrera på en person.
- Tiden räknas från att uppdraget tas tills det markeras klart. Uppdrag som tas och klaras direkt (under 30 sekunder, till exempel via "Klart" i notisen) får ingen tid, men räknas ändå.
- Historiken sparas separat från uppdragslistan och finns kvar även när gamla uppdrag rensas (högst 5000 godkända uppdrag). Redan godkända uppdrag tas med första gången.

```yaml
type: custom:uppdrag-stats-card
```

| Alternativ | Standard | Vad |
|---|---|---|
| `title` | | Valfri rubrik |
| `rows` | `6` | Antal uppdrag i listan |
| `show_quests`, `show_kids`, `show_weekdays`, `show_weeks` | `true` | Visa eller dölj delarna |

## Så fungerar ett uppdrag

```
skapas ──► öppet ──► taget ──► väntar på godkännande ──► godkänt (poäng)
           (notis)   (andras notis rensas)   (förälder-notis)   ▲
                        └────── sensorn ser att det är gjort ───┘
```

- **Först till kvarn.** När ett barn tar uppdraget försvinner notisen hos de andra.
- **Sensor först, annars förälder.** Ett uppdrag kan ha en verifieringsregel (t.ex. diskmaskinens dörrkontakt blir `on`). Öppnas dörren efter att barnet tagit uppdraget godkänns det direkt. Utan sensor, eller om ett barn trycker "slutfört" först, får föräldern en notis med knapparna **Godkänn** / **Inte klart**.
- **Sensorn före barnet.** Om dörren öppnas innan någon tagit uppdraget vet vi inte vem som gjorde det. Uppdraget stannar öppet, men den som tar det efteråt måste godkännas av en förälder.
- **Dubbletter.** Ange `unique_key` i automationen. Finns redan ett aktivt uppdrag med samma nyckel skapas inget nytt.
- **Utgångstid.** `expires_in` stänger öppna uppdrag som ingen tagit.
- **Poängboken** är en logg över allt som hänt. Saldo = summan. Utbetalning drar av saldot men sänker inte XP/nivå.

## Tjänster (Utvecklarverktyg > Åtgärder)

| Tjänst | Vem | Vad |
|---|---|---|
| `uppdrag.create_quest` | förälder/automation | Skapar uppdrag. Fält: `title`, `points`, `description`, `icon`, `kids`, `expires_in`, `verify_entity_id`, `verify_state`, `unique_key`. Returnerar `quest_id` och `created`. |
| `uppdrag.claim_quest` | spelare (barn och föräldrar) | Ta ett uppdrag. Skript och fysiska knappar anger `kid` (namn). |
| `uppdrag.release_quest` | spelare | Lämna tillbaka ett uppdrag du tagit (och inte gjort klart), så att någon annan kan ta det. |
| `uppdrag.complete_quest` | spelare | Säg att det är klart. |
| `uppdrag.approve_quest` / `reject_quest` | förälder | Godkänn eller skicka tillbaka med kommentar. |
| `uppdrag.cancel_quest` | förälder/automation | Ta bort via `quest_id` eller `unique_key`. |
| `uppdrag.payout` | förälder | Betala ut `amount` poäng, tomt = hela saldot. |
| `uppdrag.adjust_points` | förälder | Plus eller minus, med anledning. |
| `uppdrag.set_goal` | förälder | Mål per barn, eller `family` för familjemålet. |

Ikoner: `star`, `dishwasher`, `laundry`, `trash`, `plant`, `dog`, `vacuum`, `bed`, `table`, `snow`, `bolt`.

## Händelser och sensorer

Händelser du kan automatisera på: `uppdrag_created`, `uppdrag_claimed`, `uppdrag_completed`, `uppdrag_approved`, `uppdrag_rejected`, `uppdrag_cancelled`, `uppdrag_expired`, `uppdrag_payout`. Alla har `quest_id`, `title`, `points`, `kid_id`, `kid_name`. Exempel: blinka med lampan i barnets rum vid `uppdrag_approved`.

Sensorer: `Barnnamn saldo` (poäng, med attribut `xp`, `level`, `rank`, `streak_days`, `goal_title`, `goal_target`), samt antal öppna, pågående och väntande uppdrag.

## Startuppdrag som automationer

Byt entitetsnamn mot dina egna. `unique_key` hindrar dubbletter om triggern fyrar flera gånger.

```yaml
# Diskmaskinen klar. Dörrkontakten bevisar att någon tömt den.
- alias: "Uppdrag: töm diskmaskinen"
  triggers:
    - trigger: state
      entity_id: binary_sensor.diskmaskin_klar
      to: "on"
  actions:
    - action: uppdrag.create_quest
      data:
        title: Töm diskmaskinen
        description: Ställ in allt på plats.
        icon: dishwasher
        points: 10
        expires_in: { hours: 4 }
        verify_entity_id: binary_sensor.diskmaskin_dorr
        verify_state: "on"
        unique_key: diskmaskin

# Tvätten klar (effekten faller under 3 W i två minuter)
- alias: "Uppdrag: häng tvätten"
  triggers:
    - trigger: numeric_state
      entity_id: sensor.tvattmaskin_effekt
      below: 3
      for: "00:02:00"
  conditions:
    - condition: state
      entity_id: input_boolean.tvatt_pagar   # sätts när maskinen startat
      state: "on"
  actions:
    - action: uppdrag.create_quest
      data:
        title: Häng tvätten
        icon: laundry
        points: 8
        expires_in: { hours: 6 }
        verify_entity_id: binary_sensor.tvattmaskin_dorr
        unique_key: tvatt

# Sophämtning imorgon (kalender med sophämtningsdagar)
- alias: "Uppdrag: ställ ut soptunnorna"
  triggers:
    - trigger: calendar
      event: start
      offset: "-7:00:00"
      entity_id: calendar.sophamtning
  actions:
    - action: uppdrag.create_quest
      data:
        title: Ställ ut soptunnorna
        icon: trash
        points: 5
        expires_in: { hours: 7 }
        unique_key: sopor

# Snö på uppfarten
- alias: "Uppdrag: skotta uppfarten"
  triggers:
    - trigger: numeric_state
      entity_id: sensor.snodjup
      above: 5
  actions:
    - action: uppdrag.create_quest
      data:
        title: Skotta uppfarten
        icon: snow
        points: 15
        expires_in: { hours: 8 }
        unique_key: snoskottning

# Torr jord i krukan
- alias: "Uppdrag: vattna blommorna"
  triggers:
    - trigger: numeric_state
      entity_id: sensor.blomma_fuktighet
      below: 20
      for: "01:00:00"
  actions:
    - action: uppdrag.create_quest
      data:
        title: Vattna blommorna
        icon: plant
        points: 3
        unique_key: blommor

# Billig el: sätt på tvätten nu (verifieras av att maskinen går igång)
- alias: "Uppdrag: kör tvätten medan elen är billig"
  triggers:
    - trigger: numeric_state
      entity_id: sensor.elpris_nu
      below: 0.5
  conditions:
    - condition: state
      entity_id: input_boolean.smutsig_tvatt
      state: "on"
  actions:
    - action: uppdrag.create_quest
      data:
        title: Sätt på tvätten, elen är billig nu
        icon: bolt
        points: 6
        expires_in: { hours: 2 }
        verify_entity_id: input_boolean.tvatt_pagar
        verify_state: "on"
        unique_key: billig_tvatt

# Hunden, varje eftermiddag, utan sensor (en förälder godkänner)
- alias: "Uppdrag: rasta hunden"
  triggers:
    - trigger: time
      at: "16:30:00"
  actions:
    - action: uppdrag.create_quest
      data:
        title: Rasta hunden
        icon: dog
        points: 8
        expires_in: { hours: 3 }
        unique_key: hund_eftermiddag
```

Fler idéer: bädda sängen (morgon), duka av och torka bordet (efter middag, kopplat till köksbelysning), töm robotdammsugarens behållare (`binary_sensor` för full behållare), släck lampor i tomma rum, städa det egna rummet på lördagar, byt sänglinne varannan vecka.

Ett uppdrag till bara ett barn: lägg till `kids: [Elin]` (namn eller användar-id).

## Notiser

Notiserna går via HA-appen (`notify.mobile_app_*`), till de enheter som är registrerade på barnets användare. Nya uppdrag har knapparna **Jag tar det!** och **Klart** (om man glömde ta uppdraget: det tas och markeras klart i ett steg), föräldrar får **Godkänn** och **Inte klart**. Notiser om nya uppdrag respekterar tysta timmar och dagsgränsen; uppdraget syns alltid i panelen.

## Data och säkerhet

- Allt sparas lokalt i `/config/.storage/uppdrag.data` och följer med i HA-backuper.
- Panelen laddar inga externa filer eller typsnitt.
- Spelare (barn och föräldrar) kan bara ta och slutföra uppdrag åt sig själva. Godkänna, avbryta, betala ut, justera och sätta mål kräver förälder (eller en automation/skript, som saknar användare). Uppdrag som en förälder gör godkänns direkt, utan att någon annan behöver godkänna.

## Utveckling

```
python3 -m unittest discover -s tests          # spelmotorn, utan Home Assistant
pip install -r requirements_test.txt
pytest                                          # allt, inklusive tester mot riktig Home Assistant
ruff check . && ruff format --check .
```

Spelmotorn (`engine.py`) har inga HA-beroenden. Panelen är en vanlig web component i `frontend/uppdrag-panel.js`, utan byggsteg.

### Släppa en ny version

Tagga bara: `git tag v0.3.0 && git push origin v0.3.0`. Flödet *Release* skriver versionen från taggen till `manifest.json` och `const.py` på main, lägger till ett avsnitt i `CHANGELOG.md` (mergade pull requests sedan förra taggen) och skapar GitHub-releasen med `uppdrag.zip`, som HACS laddar ner. Du behöver alltså inte höja versionen för hand. Taggen får vara vX.Y.Z.

### HACS

CI kör hassfest och HACS:s egen validering dagligen. För att hamna i HACS standardlista (så att man slipper lägga till databasen manuellt) krävs en publik databas med beskrivning och ämnesord, minst en release och gröna valideringar. Därefter görs en pull request mot `hacs/default`.
