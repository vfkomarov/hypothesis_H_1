# Робоча тека локалізованих проблем (`tracks/`) — вектори напрямів `{H_1}`

> **Призначення:** накопичення аргументації, архівних фрагментів, контрприкладів і формалізацій за окремими локалізованими проблемами («зернами»), не розмиваючи мета-рівневого каркаса зафіксованої третьої редакції [`TeX_v3/`](../TeX_v3/README.md). Напрацювання звідси формують доказову базу для активної четвертої редакції [`TeX_v4/`](../TeX_v4/README.md) та окремих спеціалізованих препринтів (*Agenda III*).

---

## 1. Легенда статусів і кошиків інтеграції

- **Статуси треку:**
  - `[seed]` — початкове зерно з мета-постановкою, архівною прив'язкою та списком питань;
  - `[active]` — активне обговорення, накопичення розрахунків, формалізацій і літератури;
  - `[drafted]` — сформовано узгоджене формулювання, готове до інтеграції або окремої статті;
  - `[integrated-v4]` — перенесено у відповідний шар `TeX_v4/` чи окремий препринт.
- **Кошики (`docs/07_AUDIT_RETROSPECTIVE_2013_2020.md`):**
  - `A` — точкове підсилення мета-рівня (`TeX_v4/` і ядро словника);
  - `B` — дидактичні виноски (`\footnote{...}` у `TeX_v4/`);
  - `C` — окремі спеціалізовані треки й препринти (*Agenda III*).

---

## 2. Пріоритетні треки (`01`–`04`)

| № | Файл треку | Шар | Кошик | Статус | Ключова проблема |
| :---: | :--- | :---: | :---: | :---: | :--- |
| `01` | [01_identity_09_eq_1_and_cycle_metric_collapse.md](01_identity_09_eq_1_and_cycle_metric_collapse.md) | I | `B / C` | `[seed]` | Тотожність $0.(9)=1$, колапс спряженої метрики циклів, `0 ↔ 1 ↔ ∞` |
| `02` | [02_equilibrium_phase_flow_and_relativity.md](02_equilibrium_phase_flow_and_relativity.md) | II | `C` | `[seed]` | Рівноважний плин фазового потоку, максимум темпу еволюції, природа ТВ та *drag* |
| `03` | [03_cfl_shannon_bh_rotation_coherent_surface.md](03_cfl_shannon_bh_rotation_coherent_surface.md) | II | `C` | `[seed]` | Умова КФЛ, межа Найквіста–Шеннона, період обертання ЧД та «поверхня» когерентної еволюції |
| `04` | [04_preconditions_invariant_fractal_dimension.md](04_preconditions_invariant_fractal_dimension.md) | I–II | `C` | `[seed]` | Прекондиції просторової інваріантної фрактальної розмірності ($D=4$, $d_s=4/3$, $d_c=6$) |

---

## 3. Неінтегровані вузли з аудиту Ретроспективи за шарами (`05`–`21`)

### Шар I. Онтолого-топологічний і математичний (`05`–`07`)

| № | Файл треку | Кошик | Статус | Ключовий вузол |
| :---: | :--- | :---: | :---: | :--- |
| `05` | [05_axiom_of_choice_continuum_and_renormalization.md](05_axiom_of_choice_continuum_and_renormalization.md) | `C` | `[seed]` | `AC ↔ ізольована система`, критика форсингу Коена, CH і неперенормовність самореференції |
| `06` | [06_pointless_topology_locales_and_algebra_monolith.md](06_pointless_topology_locales_and_algebra_monolith.md) | `C` | `[seed]` | Безточкові локалі/топоси, `terminal manifold`, асиметрія простору й алгебри, прості числа |
| `07` | [07_no_evolution_no_creation_and_holistic_meme.md](07_no_evolution_no_creation_and_holistic_meme.md) | `A / B` | `[seed]` | Формула `NO EVOLUTION = NO CREATION`, мем як фізична система, інтеграл як модель цілісності |

### Шар II. Динаміко-фізичний (`08`–`13`)

| № | Файл треку | Кошик | Статус | Ключовий вузол |
| :---: | :--- | :---: | :---: | :--- |
| `08` | [08_phase_flow_invariants_lyapunov_and_topological_entropy.md](08_phase_flow_invariants_lyapunov_and_topological_entropy.md) | `A / C` | `[seed]` | Інваріанти фазового потоку, експоненти Ляпунова, декогеренція, топологічна ентропія, Нетер |
| `09` | [09_information_energy_equivalence_and_communication_economy.md](09_information_energy_equivalence_and_communication_economy.md) | `A` | `[seed]` | Еквівалентність інформації (топології) та енергії, закон енергетичної економії комунікації |
| `10` | [10_cyclical_orbits_automata_and_inverted_uncertainty.md](10_cyclical_orbits_automata_and_inverted_uncertainty.md) | `C` | `[seed]` | Циклічні орбіти як бістабільні автомати, СОК-головка Тьюрінга, «вивернутий» принцип невизначеності |
| `11` | [11_lcs_stiff_system_confinement_and_chirality.md](11_lcs_stiff_system_confinement_and_chirality.md) | `C` | `[seed]` | Сильно жорстка система, LCS, конфайнмент у гіпергеометрії, кваркова естафета, *chiral inversion symmetry* |
| `12` | [12_mach_principle_coherence_and_inertial_frames.md](12_mach_principle_coherence_and_inertial_frames.md) | `C` | `[seed]` | Принцип Маха через когерентність, Ейлер vs Лагранж, тест `COHERENT EVOLUTION`, СТВ vs ЗТВ |
| `13` | [13_stochastic_cascade_resonance_and_noise_cutoffs.md](13_stochastic_cascade_resonance_and_noise_cutoffs.md) | `B / C` | `[seed]` | Стохастичний каскадний резонанс, верхня частотна межа білого шуму, затухання й пік $1/f$ |

### Шар III. Епістемологічний і методологічний (`14`–`17`)

| № | Файл треку | Кошик | Статус | Ключовий вузол |
| :---: | :--- | :---: | :---: | :--- |
| `14` | [14_terminal_cap_axiom_and_faith_equals_entropy.md](14_terminal_cap_axiom_and_faith_equals_entropy.md) | `A` | `[seed]` | `terminal cap axiom` (`null-address`), `FAITH = ENTROPY`, універсальні заглушки теорій |
| `15` | [15_agnosticism_critical_vs_subcritical_and_taboo_bias.md](15_agnosticism_critical_vs_subcritical_and_taboo_bias.md) | `A / B` | `[seed]` | Агностицизм, `axiom = dogma`, критичне vs субкритичне мислення, «неможливий вибір» |
| `16` | [16_hermeneutic_triad_and_anti_phenomenology.md](16_hermeneutic_triad_and_anti_phenomenology.md) | `B / C` | `[seed]` | Тріада Полані–Бетті–Гадамер, «професійних філософів не існує», `invariance = neutrality` |
| `17` | [17_observer_non_invariance_and_statistics_of_silence.md](17_observer_non_invariance_and_statistics_of_silence.md) | `A / B` | `[seed]` | Фізичний vs абстрактний спостерігач, *receiver-dependent* вимірювання, «статистика мовчання» |

### Шар IV. Еволюційно-когнітивний, біологія, соціум і ШІ (`18`–`21`)

| № | Файл треку | Кошик | Статус | Ключовий вузол |
| :---: | :--- | :---: | :---: | :--- |
| `18` | [18_locus_of_ego_and_consciousness_ontogenesis.md](18_locus_of_ego_and_consciousness_ontogenesis.md) | `A` | `[seed]` | `locus of ego`, колапс самосвідомості, дві опорні точки онтогенезу мозку, розуміння як відчуття |
| `19` | [19_neurophysics_window_function_dopamine_and_chirality.md](19_neurophysics_window_function_dopamine_and_chirality.md) | `B / C` | `[seed]` | Віконна функція мозку, голографічна пам'ять ($1/f$), дофамін $P=0.5$, хіральність, шизофренія vs аутизм |
| `20` | [20_mirror_law_and_sittlichkeit_autopoiesis.md](20_mirror_law_and_sittlichkeit_autopoiesis.md) | `C` | `[seed]` | Дзеркальний закон (*Mirror Law*) та фізико-кібернетична *Sittlichkeit* проти формальної моралі |
| `21` | [21_ai_limits_technological_singularity_and_bio_to_phys.md](21_ai_limits_technological_singularity_and_bio_to_phys.md) | `B / C` | `[seed]` | Загрози та межа оригінальності ШІ, двоїста Сингулярність, екстрасоматика, `road from biology to physics` |

### Наскрізні концептуальні треки (розвиток `TeX_v3` → `TeX_v4`)

| № | Файл треку | Кошик | Статус | Ключовий вузол |
| :---: | :--- | :---: | :---: | :--- |
| `22` | [22_interface_cybernetics_and_formal_systems.md](22_interface_cybernetics_and_formal_systems.md) | `A` | `[integrated-v4]` | Кібернетичний Інтерфейс як режим спряження: універсальне іменування формальних систем і комунікації |

---

## 4. Правила додавання нового треку

1. Скопіювати шаблон [`_TEMPLATE.md`](_TEMPLATE.md) у файл із наступним порядковим номером (`23_short_slug.md`).
2. Заповнити метадані, мета-постановку проблеми, відомі архівні посилання та стартовий список питань.
3. Додати рядок у відповідну таблицю цього індексу (`00_INDEX.md`).
4. При розширенні дискусії фіксувати дату, аргументи й літературу в розділі `5. Журнал дискусій та напрацювань`, оновлюючи статус треку.
