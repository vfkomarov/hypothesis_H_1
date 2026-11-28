# `TeX_v3/` — Третя редакція проєкту `{H_1}` (*De philosophia ab initio*, v3.0, UA + EN)

Ця тека містить третю редакцію програмної праці *De philosophia ab initio* українською (`monograph_ua/`) та англійською (`monograph_en/`) мовами, а також синхронізоване двомовне ядро словника (`v0.5`), відокремлені від попередніх ітерацій у `TeX/` (історичний архів чернеток) та `TeX_v2/` (перше систематичне наближення).

## Ключові принципи третьої редакції

1. **Очищення основного тексту та абстрагування:** основна лінія викладу зосереджена на мета-рівні інваріантного зерна ($\mathcal{I}_1$–$\mathcal{I}_4$) та його чотирьох проєкцій; усі наочні дидактичні приклади, історичні кейси та аналогії перенесено у виноски внизу сторінок (`\footnote{...}`).
2. **Усунення логіко-фізичних вразливостей:**
   - введено ключову дистинкцію `self-awareness` (множинна локалізована самосвідомість / `ego`) vs `consciousness` (асимптотично унітарна свідомість / полюс `superego` та холізму);
   - розмежовано синтаксичну неповноту Геделя, зовнішність істиннісної семантики (Тарський) та фізико-інформаційну відкритість внутрішнього спостерігача (Вольперт);
   - зафіксовано мета-статус функціоналу зв'язності $I(\cdot)$ на рівні «чорної скриньки» (раціоналізація без гарантії замкненої математичної формули) та застереження щодо переносників взаємодії;
   - розкрито позицію `{H_1}` щодо нерівностей Белла, зв'язок граничного білого шуму з внутрішнім рожевим ($1/f$) шумом СОК, коректне розведення розмірностей $D$ (простір-час) і $d$ (простір вкладення) та точний статус анзацу Александера–Орбаха;
   - уточнено опис схеми `Self-centered.png` (включно зі спільною точкою дотику на `Edge of coherent evolution`), критерії фальсифікації та позиціонування `{H_1}` у сучасному науковому ландшафті.
3. **Асимптотична обмеженість формалізації:** зафіксовано методологічний принцип, що будь-яка внутрішня формалізація є асимптотично обмеженою, а гіпотетична «чиста» фінальна теорія на межі абсолютної інваріантності втрачає локальну прогностичну користь.
4. **Технічна чистота LaTeX:** виправлено граматику латинської назви (*De philosophia ab initio*), усунуто попередження `hyperref`/таблиць/верстки, додано перехресні посилання на розділи й Додаток A та вбудовані TikZ-схеми в обох мовних версіях.

## Структура

```text
TeX_v3/
├── common/
│   ├── preamble.tex                      # Спільна преамбула (UA/EN, TikZ, tabularx, гіперпосилання)
│   ├── meta_ua.tex                       # Авторські реквізити й афіліація (UA)
│   └── meta_en.tex                       # Author metadata and affiliation (EN)
├── bib/
│   └── references.bib                    # Верифікована кураторська бібліографія (v3.0)
├── figures/
│   ├── self_centered.png                 # Схема масштабно-інваріантного самоцентрованого світу
│   ├── fig_architecture_ua.tex           # TikZ (UA): архітектура 4 проєкцій інваріантного зерна
│   ├── fig_architecture_en.tex           # TikZ (EN): center-invariant architecture diagram
│   ├── fig_superstructure_ua.tex         # TikZ (UA): нелінійна динамічна інверсія та поляризація
│   └── fig_superstructure_en.tex         # TikZ (EN): superstructure tiers and inversion diagram
├── glossary/
│   ├── h1_glossary_core_ua.tex           # Окрема збірка ядра словника {H_1} (v0.5, UA)
│   ├── h1_glossary_core_en.tex           # Standalone Core Glossary of {H_1} (v0.5, EN)
│   ├── entries_core_ua.tex               # 15 ядерних статей українською (з цитуваннями)
│   └── entries_core_en.tex               # 15 ядерних статей англійською (синхронізовано з v3.0)
├── monograph_ua/
│   ├── de_philosophia_ab_initio_ua.tex   # Головний файл української редакції (v3.0)
│   └── sections/                         # Модульні розділи (00_intro_ua .. 05_agenda_ua)
├── monograph_en/
│   ├── de_philosophia_ab_initio_en.tex   # Main file of the English edition (v3.0)
│   └── sections/                         # Modular sections (00_intro_en .. 05_agenda_en)
├── rebuild.bat                           # Пакетний файл повної збірки UA + EN + Glossary
└── build/                                # Зібрані PDF (проміжні артефакти компіляції ігноруються git)
```

## Збірка

Автоматична повна збірка всіх чотирьох PDF (`de_philosophia_ab_initio_ua.pdf`, `de_philosophia_ab_initio_en.pdf`, `h1_glossary_core_ua.pdf`, `h1_glossary_core_en.pdf`):

```powershell
.\TeX_v3\rebuild.bat
```

Або вручну з кореня `TeX_v3/`:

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
