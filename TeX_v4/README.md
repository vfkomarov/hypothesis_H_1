# `TeX_v4/` — Четверта редакція проєкту `{H_1}` (*De philosophia ab initio*, v4.0-draft, UA + EN)

Ця тека містить активну четверту редакцію програмної праці *De philosophia ab initio* українською (`monograph_ua/`) та англійською (`monograph_en/`) мовами, а також синхронізоване двомовне ядро словника (`v0.6`), клоноване із зафіксованої опублікованої третьої редакції `TeX_v3/`.

## Ключові оновлення четвертої редакції (відносно `TeX_v3/`)

1. **Кібернетична концепція Інтерфейсу (`Варіант 1`, [трек 22](../tracks/22_interface_cybernetics_and_formal_systems.md)):**
   - статтю №4 Ядра словника (`v0.6`, UA + EN) розширено у функціональну тріаду **«Комунікація, Інформація та Інтерфейс»**: Інтерфейс визначено як аутопоетично сформований стійкий режим спряження на межі взаємодії систем ($I_{\mathrm{ext}}$), що здійснює редукцію розмірності (Ешбі) та двонаправлену трансформацію станів зі збереженням глобальних топологічних інваріантів;
   - уніфіковано іменування формальних систем (математики, логіки, мов, біологічних чуттів) уздовж єдиного спектра ентропійної жорсткості (Розділи 1.4, 3.2);
   - проведено чітке позиціонування проти декоративної «ширми» в теорії інтерфейсу сприйняття Д. Гоффмана (Розділи 1.4 і 5.2).
2. **Синхронізація з робочою текою досліджень (`tracks/`):** локалізовані вектори проблем (треки `01`–`30`) слугують накопичувальною базою для подальших оновлень `TeX_v4/` та спеціалізованих препринтів *Agenda III*.
3. **Декларативна асоціативна мапа `v2` ([mindmap/v2/](../mindmap/v2/README.md)):** двомовна (`UA + EN`) 2D-карта та 3D графова лабораторія (6 режимів із хронологічною віссю `2013→2026`, 100% покриття треків `01`–`30`), синхронізована з 4 шарами `TeX_v4/`.

Усі базові архітектурні принципи третьої редакції (очищення мета-рівня, приклади у виносках, `self-awareness` vs `consciousness`, «чорна скринька» $I(\cdot)$, асимптотична обмеженість формалізації) збережено повністю.

## Структура

```text
TeX_v4/
├── common/                            # Спільна преамбула та метадані авторів (UA / EN)
├── bib/                               # Кураторська бібліографія (v4.0, 66 джерел)
├── figures/                           # TikZ-діаграми (UA / EN) та self_centered.png
├── glossary/
│   ├── h1_glossary_core_ua.tex        # Окрема збірка ядра словника {H_1} (v0.6, UA)
│   ├── h1_glossary_core_en.tex        # Standalone Core Glossary of {H_1} (v0.6, EN)
│   ├── entries_core_ua.tex            # 15 ядерних статей українською (з цитуваннями)
│   └── entries_core_en.tex            # 15 ядерних статей англійською (синхронізовано з v4.0)
├── monograph_ua/
│   ├── de_philosophia_ab_initio_ua.tex   # Головний файл української редакції (v4.0-draft)
│   └── sections/                         # Модульні розділи (00_intro_ua .. 05_agenda_ua)
├── monograph_en/
│   ├── de_philosophia_ab_initio_en.tex   # Main file of the English edition (v4.0-draft)
│   └── sections/                         # Modular sections (00_intro_en .. 05_agenda_en)
├── rebuild.bat                           # Пакетний файл повної збірки UA + EN + Glossary
└── build/                                # Зібрані PDF (проміжні артефакти компіляції ігноруються git)
```

## Збірка

Автоматична повна збірка всіх чотирьох PDF (`de_philosophia_ab_initio_ua.pdf`, `de_philosophia_ab_initio_en.pdf`, `h1_glossary_core_ua.pdf`, `h1_glossary_core_en.pdf`):

```powershell
.\TeX_v4\rebuild.bat
```

Або вручну з кореня `TeX_v4/`:

```powershell
# Монографія (UA)
pdflatex -interaction=nonstopmode -output-directory=build monograph_ua/de_philosophia_ab_initio_ua.tex
bibtex build/de_philosophia_ab_initio_ua
pdflatex -interaction=nonstopmode -output-directory=build monograph_ua/de_philosophia_ab_initio_ua.tex
pdflatex -interaction=nonstopmode -output-directory=build monograph_ua/de_philosophia_ab_initio_ua.tex

# Монографія (EN)
pdflatex -interaction=nonstopmode -output-directory=build monograph_en/de_philosophia_ab_initio_en.tex
bibtex build/de_philosophia_ab_initio_en
pdflatex -interaction=nonstopmode -output-directory=build monograph_en/de_philosophia_ab_initio_en.tex
pdflatex -interaction=nonstopmode -output-directory=build monograph_en/de_philosophia_ab_initio_en.tex

# Ядро словника (UA)
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_ua.tex
bibtex build/h1_glossary_core_ua
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_ua.tex
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_ua.tex

# Ядро словника (EN)
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_en.tex
bibtex build/h1_glossary_core_en
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_en.tex
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_en.tex
```
