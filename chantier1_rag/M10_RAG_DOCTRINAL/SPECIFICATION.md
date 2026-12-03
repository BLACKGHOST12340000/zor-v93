# M10 — SPÉCIFICATION DES RANGS ET FICHES (v1.0)

## Trois rangs, pas un tas unique

| Rang | Ce qui y entre | Ce qui n'y entre pas |
|------|---------------|---------------------|
| **N1** | Texte du Coran. Sahih al-Bukhari et Sahih Muslim, numérotés (Sunnah.com) | Traduction seule. Tafsir. Fatwa de site. |
| **N2** | Tafsir par les athar, collé au verset (Ibn Kathir, al-Tabari, al-Sa'di) | Un tafsir d'une autre école sans étiquette. |
| **Hors corpus** | — | Dar al-Ifta, Al-Azhar, IslamQA, CEFR — même s'ils citent un verset. |

## Fiche minimale (obligatoire pour G-54)

Chaque fichier dans `corpus/` doit respecter ce format texte :

```
textid: quran:2:255
rang: N1
livre: Coran
edition: Tanzil uthmani
lieu: 2:255
arabe: ...
traduction: Saheeh International
url: https://quran.com/2/255
date_releve: 2026-11-22
```

```
textid: bukhari:128
rang: N1
livre: Sahih al-Bukhari
edition: Sunnah.com / Muhsin Khan
lieu: 128
grade: sahih (recueil)
url: https://sunnah.com/bukhari:128
date_releve: 2026-11-22
```

### Règles de validation
- **Pas de fiche sans `lieu` et sans `url`.**
- **Pas de placeholder** `[VERDICT_PLACEHOLDER]` ou similaire dans le contenu.
- **Chaque hadith en N1 doit porter un `grade`.**
- **Chaque tafsir en N2 doit porter une étiquette d'école** (ex: `ecole: salafi`).
- L'arabe prime sur toute traduction. La traduction est stockée avec le nom du traducteur, jamais comme si c'était le texte sacré.

## Hors M10
Dar al-Ifta, Al-Azhar, IslamQA, CEFR et sites similaires n'entrent pas dans le corpus, même s'ils citent un verset. Ils peuvent être consultés par RAVEN hors pipeline, mais pas indexés.

::ZOR//M10_SPECIFICATION::
