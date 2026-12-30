# Сопоставление кода AlgorithmMaster2 за период практики и после доработки

В файле works/views.py совпали 147 функций верхнего уровня. В них насчитывается 2 254 оператора Python по методу count_code.py. Этот результат относится к веб-платформе в целом. Он не подтверждает личное авторство, согласование методики с руководителем или выполнение норматива одним модулем машинного обучения.

- [Версия от 04.12.2026](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py)
- [Версия после доработки](https://github.com/cloud4316/AlgorithmMaster2/blob/675e7400514cf89c5c09f2721bf12903a1594422/works/views.py)

## Методика

Сравниваются синтаксические деревья функций с одинаковыми именами. Номера строк и комментарии не влияют на результат. Изменённые функции исключены целиком. В подсчёт не входят импорты, объявления классов и функций, pass, global, nonlocal и отдельные константы, включая строки документации. Тесты, разметка и блокнот не учитываются. Новая сверка выгрузки в объём за период практики не включена.

Для проверки в полной копии репозитория выполните в Git Bash или Linux

```bash
git show d09a39a9f9c950e47f50610e0c270f0a2e210512:works/views.py > /tmp/algorithm_views_dec04.py
git show 675e7400514cf89c5c09f2721bf12903a1594422:works/views.py > /tmp/algorithm_views_dec30.py
python compare_functions.py /tmp/algorithm_views_dec04.py /tmp/algorithm_views_dec30.py
```

## Совпадающие функции

Ссылки ведут к строкам версии от 4 декабря. Для защиты следует выделить только функции, действительно разработанные студентом, и показать историю их создания.

| Функция | Строки | Операторы |
|---|---:|---:|
| `_safe_json` | [37–39](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L37-L39) | 1 |
| `_read_solution_code` | [42–63](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L42-L63) | 15 |
| `_notify_email` | [66–81](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L66-L81) | 4 |
| `_ensure_achievements` | [104–110](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L104-L110) | 2 |
| `check_achievements` | [112–170](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L112-L170) | 27 |
| `_sync_user_progress` | [173–200](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L173-L200) | 12 |
| `_active_announcements` | [203–213](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L203-L213) | 3 |
| `home` | [216–296](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L216-L296) | 38 |
| `register` | [299–338](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L299-L338) | 20 |
| `custom_login` | [341–401](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L341-L401) | 34 |
| `_subjects_for_group` | [413–422](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L413-L422) | 8 |
| `_get_allowed_subjects` | [425–433](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L425-L433) | 4 |
| `_assign_subjects_by_group` | [436–443](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L436-L443) | 6 |
| `_staff_required` | [446–457](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L446-L457) | 7 |
| `admin_panel` | [461–543](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L461-L543) | 37 |
| `approve_user` | [548–567](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L548-L567) | 9 |
| `reject_user` | [572–578](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L572-L578) | 5 |
| `deactivate_user` | [583–589](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L583-L589) | 5 |
| `create_user` | [593–652](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L593-L652) | 30 |
| `set_subject_access` | [657–673](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L657-L673) | 10 |
| `bulk_subject_access` | [678–698](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L678-L698) | 16 |
| `reset_password` | [703–719](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L703-L719) | 14 |
| `reset_student_account` | [724–748](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L724-L748) | 16 |
| `rename_user` | [753–765](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L753-L765) | 12 |
| `work_list` | [771–893](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L771-L893) | 74 |
| `work_detail` | [897–962](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L897-L962) | 33 |
| `submission` | [966–989](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L966-L989) | 20 |
| `_fix_encoding_if_text` | [994–1002](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L994-L1002) | 7 |
| `profile` | [1033–1092](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1033-L1092) | 44 |
| `student_profile` | [1096–1144](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1096-L1144) | 20 |
| `get_session_time` | [1149–1167](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1149-L1167) | 17 |
| `get_activity_data` | [1172–1196](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1172-L1196) | 22 |
| `check_code` | [1201–1230](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1201-L1230) | 18 |
| `get_check_status` | [1235–1250](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1235-L1250) | 10 |
| `test_code_locally` | [1255–1317](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1255-L1317) | 31 |
| `results` | [1321–1327](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1321-L1327) | 3 |
| `works_userprogress` | [1331–1351](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1331-L1351) | 14 |
| `solution_detail` | [1355–1395](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1355-L1395) | 20 |
| `theory_list` | [1404–1450](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1404-L1450) | 28 |
| `theory_lesson` | [1453–1513](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1453-L1513) | 30 |
| `mark_lesson_done` | [1518–1528](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1518-L1528) | 7 |
| `save_notes` | [1535–1549](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1535-L1549) | 9 |
| `switch_subject` | [1554–1565](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1554-L1565) | 10 |
| `create_announcement` | [1571–1596](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1571-L1596) | 20 |
| `deactivate_announcement` | [1601–1607](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1601-L1607) | 6 |
| `announcement_list` | [1611–1632](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1611-L1632) | 16 |
| `_theory_complete_for_quiz` | [1639–1654](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1639-L1654) | 7 |
| `quiz_list` | [1658–1728](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1658-L1728) | 29 |
| `_record_quiz_start` | [1737–1740](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1737-L1740) | 2 |
| `_check_quiz_rate_limit` | [1743–1752](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1743-L1752) | 3 |
| `quiz_detail` | [1756–1783](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1756-L1783) | 13 |
| `quiz_adaptive` | [1787–1836](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1787-L1836) | 20 |
| `check_quiz_answer` | [1841–1866](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1841-L1866) | 12 |
| `_is_ajax` | [1869–1871](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1869-L1871) | 1 |
| `_quiz_error` | [1874–1879](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1874-L1879) | 4 |
| `submit_quiz` | [1884–1995](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L1884-L1995) | 64 |
| `quiz_result` | [2000–2025](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2000-L2025) | 13 |
| `check_plagiarism` | [2030–2044](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2030-L2044) | 9 |
| `recheck_doc` | [2049–2071](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2049-L2071) | 11 |
| `playground` | [2111–2116](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2111-L2116) | 4 |
| `_pygrid_rounds` | [2119–2121](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2119-L2121) | 2 |
| `pygrid_game` | [2125–2127](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2125-L2127) | 1 |
| `pygrid_beta` | [2130–2134](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2130-L2134) | 3 |
| `project_list` | [2142–2146](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2142-L2146) | 2 |
| `project_editor` | [2150–2161](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2150-L2161) | 5 |
| `project_save` | [2166–2203](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2166-L2203) | 23 |
| `project_delete` | [2208–2213](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2208-L2213) | 3 |
| `teacher_projects` | [2217–2238](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2217-L2238) | 11 |
| `notifications_view` | [2246–2250](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2246-L2250) | 3 |
| `mark_notification_read` | [2255–2257](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2255-L2257) | 2 |
| `notifications_count` | [2262–2264](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2262-L2264) | 2 |
| `gradebook` | [2272–2339](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2272-L2339) | 38 |
| `teacher_solutions` | [2347–2378](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2347-L2378) | 16 |
| `manual_grade` | [2383–2452](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2383-L2452) | 32 |
| `leaderboard` | [2460–2503](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2460-L2503) | 16 |
| `theory_search` | [2511–2526](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2511-L2526) | 9 |
| `dev_reload` | [2535–2565](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2535-L2565) | 19 |
| `about` | [2568–2569](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2568-L2569) | 1 |
| `quiz_history` | [2573–2602](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2573-L2602) | 16 |
| `change_password` | [2609–2640](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2609-L2640) | 19 |
| `solution_history` | [2648–2673](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2648-L2673) | 13 |
| `solution_diff` | [2677–2700](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2677-L2700) | 9 |
| `plagiarism_check` | [2704–2744](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2704-L2744) | 14 |
| `add_line_comment` | [2748–2765](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2748-L2765) | 11 |
| `teacher_analytics` | [2773–2882](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2773-L2882) | 44 |
| `teacher_analytics_quiz_table` | [2886–2949](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2886-L2949) | 34 |
| `unlock_hint` | [2954–2966](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2954-L2966) | 11 |
| `request_deadline_extension` | [2971–2987](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2971-L2987) | 12 |
| `approve_deadline_extension` | [2992–3024](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L2992-L3024) | 18 |
| `export_gradebook_excel` | [3028–3136](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3028-L3136) | 74 |
| `export_gradebook_csv` | [3140–3198](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3140-L3198) | 36 |
| `get_module_unlock_status` | [3205–3231](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3205-L3231) | 12 |
| `circuit_editor` | [3239–3245](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3239-L3245) | 2 |
| `pid_simulator` | [3248–3250](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3248-L3250) | 1 |
| `graph_builder` | [3253–3255](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3253-L3255) | 1 |
| `circuit_editor_free` | [3259–3264](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3259-L3264) | 1 |
| `circuit_save` | [3269–3283](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3269-L3283) | 9 |
| `circuit_submit` | [3288–3313](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3288-L3313) | 12 |
| `circuit_solution_detail` | [3317–3325](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3317-L3325) | 4 |
| `circuit_review` | [3329–3355](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3329-L3355) | 16 |
| `circuit_solutions_list` | [3359–3370](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3359-L3370) | 7 |
| `_archive_coursework_file` | [3377–3392](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3377-L3392) | 11 |
| `_notify_staff_coursework_submitted` | [3395–3404](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3395-L3404) | 3 |
| `coursework_list` | [3408–3429](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3408-L3429) | 11 |
| `coursework_versions` | [3433–3436](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3433-L3436) | 2 |
| `coursework_assign` | [3441–3492](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3441-L3492) | 31 |
| `coursework_review` | [3497–3534](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3497-L3534) | 21 |
| `coursework_delete` | [3539–3543](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3539-L3543) | 4 |
| `coursework_submit_new` | [3548–3585](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3548-L3585) | 28 |
| `coursework_submit` | [3590–3619](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3590-L3619) | 22 |
| `algo_visualizer` | [3627–3628](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3627-L3628) | 1 |
| `pygrid_score_submit` | [3637–3652](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3637-L3652) | 13 |
| `pygrid_leaderboard` | [3656–3675](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3656-L3675) | 8 |
| `mark_review_done` | [3680–3685](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3680-L3685) | 4 |
| `submit_all_for_review` | [3690–3746](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L3690-L3746) | 20 |
| `checklist_list` | [4076–4084](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4076-L4084) | 3 |
| `checklist_create` | [4088–4151](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4088-L4151) | 34 |
| `checklist_view` | [4155–4178](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4155-L4178) | 13 |
| `lesson_scenario` | [4182–4223](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4182-L4223) | 9 |
| `checklist_delete` | [4227–4234](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4227-L4234) | 6 |
| `generate_title_page` | [4238–4331](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4238-L4331) | 54 |
| `_defense_models` | [4339–4341](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4339-L4341) | 1 |
| `_create_quick_defense` | [4349–4371](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4349-L4371) | 12 |
| `_clamp_int` | [4374–4378](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4374-L4378) | 3 |
| `_defense_back` | [4381–4383](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4381-L4383) | 1 |
| `defense_create` | [4388–4433](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4388-L4433) | 27 |
| `defense_suggest` | [4438–4447](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4438-L4447) | 6 |
| `defense_delete` | [4452–4462](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4452-L4462) | 10 |
| `my_defenses` | [4466–4474](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4466-L4474) | 5 |
| `defense_take` | [4478–4503](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4478-L4503) | 14 |
| `defense_save` | [4508–4547](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4508-L4547) | 28 |
| `_quick_close_expired` | [4550–4557](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4550-L4557) | 6 |
| `defense_next` | [4562–4612](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4562-L4612) | 31 |
| `defense_review` | [4617–4637](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4617-L4637) | 15 |
| `site_updates_seen` | [4643–4651](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4643-L4651) | 5 |
| `privacy_policy` | [4658–4660](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4658-L4660) | 1 |
| `pd_consent_text` | [4663–4665](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4663-L4665) | 1 |
| `pd_consent_parent` | [4668–4670](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4668-L4670) | 1 |
| `pd_consent_accept` | [4674–4688](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4674-L4688) | 12 |
| `my_data_export` | [4695–4703](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4695-L4703) | 4 |
| `pd_withdraw` | [4708–4734](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4708-L4734) | 16 |
| `protected_media` | [4741–4756](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4741-L4756) | 9 |
| `_current_subject` | [4763–4765](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4763-L4765) | 2 |
| `final_exam` | [4770–4831](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4770-L4831) | 52 |
| `_mass_submit_final_exams` | [4834–4869](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4834-L4869) | 25 |
| `final_exam_list` | [4874–4955](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4874-L4955) | 56 |
| `final_exam_review` | [4960–5038](https://github.com/cloud4316/AlgorithmMaster2/blob/d09a39a9f9c950e47f50610e0c270f0a2e210512/works/views.py#L4960-L5038) | 63 |
| **Итого** | **147 функций** | **2 254** |
