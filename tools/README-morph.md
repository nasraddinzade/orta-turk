# Морфологическая проверка малых языков

Словари и грамматики берутся из проекта Apertium (репозитории apertium-nog, -kum, -krc, -gag, -crh, -kaa, лицензия GPL-3). В этот репозиторий они не копируются.

1. `git clone https://github.com/apertium/apertium-nog` и остальные пять.
2. `pip install hfst`. На Python 3.13 сборка занимает около десяти минут, и нужна замена удалённого модуля `imp` (функции `find_module` и `load_module` через `importlib`).
3. `hfst.compile_lexc_file`, потом `hfst.compile_twolc_file`, потом `compose_intersect`, `minimize`, `invert`, `lookup_optimize`, и записать в `~/morph/<код>.hfst`.
4. `python3 tools/check_native.py nog файл.txt --morph`.

Сколько слов настоящего текста узнают анализаторы. Крымскотатарский 97%, карачаево-балкарский 99% (на текстах самого Apertium), гагаузский 79%, кумыкский 76%. Ногайский словарь самый маленький, по нему неузнанное слово ещё не ошибка.
