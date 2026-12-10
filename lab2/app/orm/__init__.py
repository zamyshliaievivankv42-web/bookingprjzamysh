"""ORM-реалізація компонента Model (ЛР2, SQLAlchemy 2.x).

Модулі пакета:

* :mod:`entities`     - відображення таблиць БД на класи;
* :mod:`session`      - Engine і фабрика сесій;
* :mod:`repositories` - об'єктний CRUD для п'яти таблиць;
* :mod:`store`        - функціональний фасад, яким користується Model;
* :mod:`database`     - заміна ``app.db.Database`` з тим самим інтерфейсом;
* :mod:`smoke`        - сценарій перевірки ORM-шару.
"""
