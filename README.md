# Rum-Scener & Lys-Fade (`rum_scener`)

[![CI](https://github.com/MRDonnii/rum_scener/actions/workflows/ci.yml/badge.svg)](https://github.com/MRDonnii/rum_scener/actions/workflows/ci.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)

En generisk Home Assistant-integration på dansk og engelsk, der samler **Filmlys**, **Sovetilstand** og **Central Lys-Fade** pr. rum i én samlet løsning uden lange YAML-pakker.

---

## Funktioner

- **Filmlys (manuel & automatisk):**
  - Slukker rummets hovedlys blødt med husets globale `fade_sluk`-tid.
  - Dæmper hyggelys/ambient-lamper til rummets valgte film-lysstyrke (`%`, standard `15 %`) med `fade_taend`.
  - Kan pause rummets presence-automation under filmen og tænde den igen bagefter.
  - Valgfri **Auto-filmlys ved afspilning**: skifter automatisk til `filmlys`, når rummets `media_player` går i `playing`, og vender tilbage til `normal`, når afspilleren går i `off`, `idle` eller `standby` (forudsat at `filmlys` blev aktiveret automatisk og ikke manuelt).
  - Live-justering: ændres `number.rum_scener_<rum>_film_lysstyrke` under aktiv filmlys, opdateres ambient-lamperne med det samme.

- **Sovetilstand:**
  - Højere prioritet end både `normal`, `filmlys` og automatisk filmlys.
  - Slukker hovedlys blødt, sætter eventuelle hyggelys på rolig sove-lysstyrke (`%`, standard `10 %`, eller slukker dem hvis sat til `0 %`) og pauser presence-automationen.
  - Vagt-funktion: hvis et hovedlys tændes utilsigtet mens `sovetilstand` er aktiv, slukkes det automatisk blødt igen.

- **Central Lys-Fade:**
  - To globale tal-entiteter (`number.rum_scener_fade_taend` og `number.rum_scener_fade_sluk`) styrer overgangstider i hele huset.
  - Tjenesterne `rum_scener.soft_turn_on` og `rum_scener.soft_turn_off` gør det nemt at bruge husets centrale fade-tider i alle egne automationer og scripts.

- **Fuld UI-opsætning (Config Flow & Options Flow):**
  - Opsæt husets fade-tider og første rum direkte ved installation.
  - Tilføj, redigér og fjern flere rum når som helst under **Indstillinger → Enheder og tjenester → Rum-Scener & Lys-Fade → Konfigurér**.
  - Indeholder oversættelser til både dansk (`da`) og engelsk (`en`).

---

## Installation

### Via HACS (brugerdefineret arkiv)
1. Åbn **HACS → Integrationer → ⋮ → Brugerdefinerede arkiver**.
2. Tilføj URL'en `https://github.com/MRDonnii/rum_scener` med kategorien **Integration**.
3. Søg efter **Rum-Scener & Lys-Fade** og klik **Hent**.
4. Genstart Home Assistant, og tilføj integrationen under **Indstillinger → Enheder og tjenester → Tilføj integration**.

### Manuel installation
1. Kopiér mappen `custom_components/rum_scener` ind i din Home Assistant `config/custom_components/`-mappe.
2. Genstart Home Assistant.
3. Tilføj **Rum-Scener & Lys-Fade** via UI.

---

## Opsætning

Ved første opsætning (og ved tilføjelse/redigering af rum) vælger du:

| Felt | Beskrivelse | Standard |
|---|---|---|
| **Rumnavn** | Navn på rummet (fx `Stue` eller `Soveværelse`) | `Stue` |
| **Hovedlys** | Én eller flere lamper/grupper der slukkes ved film og søvn | `[]` |
| **Hyggelys / ambient** | Lamper der dæmpes til film- eller sovestyrke | `[]` |
| **TV / medieafspiller** | Valgfri `media_player` til automatisk filmlys | – |
| **Presence-automation** | Valgfri `automation` der pauses under film/søvn og genoptages ved normal | – |
| **Auto-filmlys ved afspilning** | Om TV-afspilning automatisk skal aktivere filmlys | `Til` |
| **Standard fade-tænd (s)** | Global overgangstid ved tænding | `0.8` |
| **Standard fade-sluk (s)** | Global overgangstid ved slukning | `2.0` |
| **Film-lysstyrke (%)** | Standard lysstyrke til filmlys | `15 %` |
| **Sove-lysstyrke (%)** | Lysstyrke til sovetilstand (`0 %` slukker hyggelys) | `10 %` |

---

## Entiteter

For hvert konfigureret rum (hvor `<rum>` er den slugificerede udgave af rumnavnet, fx `stue`):

| Entitet | Type | Beskrivelse |
|---|---|---|
| `switch.rum_scener_<rum>_filmlys` | Switch | Tænder/slukker Filmlys for rummet |
| `switch.rum_scener_<rum>_sovetilstand` | Switch | Tænder/slukker Sovetilstand for rummet |
| `switch.rum_scener_<rum>_auto_filmlys` | Switch | Slår automatisk filmlys ved TV-afspilning til/fra |
| `number.rum_scener_<rum>_film_lysstyrke` | Number | Film-lysstyrke i `%` (1–100 %) med live-opdatering |
| `sensor.rum_scener_<rum>_aktiv_tilstand` | Sensor | Viser aktiv tilstand: `normal`, `filmlys` eller `sovetilstand` |
| `button.rum_scener_<rum>_normal` | Button | Nulstiller rummet tilbage til `normal` |

Globale entiteter for hele huset:

| Entitet | Type | Beskrivelse |
|---|---|---|
| `number.rum_scener_fade_taend` | Number | Standard fade-tænd tid i sekunder (`0.0–10.0 s`) |
| `number.rum_scener_fade_sluk` | Number | Standard fade-sluk tid i sekunder (`0.0–15.0 s`) |

---

## Tjenester (Actions)

### `rum_scener.soft_turn_on`
Tænder én eller flere lamper med husets centrale `fade_taend` (eller en valgfri overgangstid).

```yaml
action: rum_scener.soft_turn_on
data:
  entity_id:
    - light.stue_loft
  brightness_pct: 65
  # transition: 1.5  # valgfri, bruger ellers number.rum_scener_fade_taend
```

### `rum_scener.soft_turn_off`
Slukker én eller flere lamper med husets centrale `fade_sluk` (eller en valgfri overgangstid).

```yaml
action: rum_scener.soft_turn_off
data:
  entity_id: light.stue_loft
  # transition: 3.0  # valgfri, bruger ellers number.rum_scener_fade_sluk
```

### `rum_scener.set_mode`
Skifter aktiv tilstand for et rum mellem `normal`, `filmlys` og `sovetilstand`.

```yaml
action: rum_scener.set_mode
data:
  room: stue   # valgfri hvis kun ét rum er konfigureret
  mode: filmlys
```

---

## Udvikling og test

```bash
pytest -v
ruff check .
```

## Licens

MIT — se [LICENSE](LICENSE).
