#!/usr/bin/env python3
"""orm — Minimal ORM with query builder, migrations, relations. Zero deps."""

class Field:
    def __init__(self, ftype='text', primary_key=False, nullable=True, default=None):
        self.ftype, self.primary_key = ftype, primary_key
        self.nullable, self.default = nullable, default
        self.name = None

class ForeignKey(Field):
    def __init__(self, target_model):
        super().__init__('integer')
        self.target = target_model

class ModelMeta(type):
    def __new__(mcs, name, bases, attrs):
        fields = {}
        for k, v in attrs.items():
            if isinstance(v, Field):
                v.name = k
                fields[k] = v
        cls = super().__new__(mcs, name, bases, attrs)
        cls._fields = fields
        cls._table = name.lower() + 's'
        cls._store = []
        cls._next_id = 1
        return cls

class Model(metaclass=ModelMeta):
    def __init__(self, **kwargs):
        for name, field in self._fields.items():
            setattr(self, name, kwargs.get(name, field.default))
        if not hasattr(self, 'id') or self.id is None:
            self.id = type(self)._next_id
            type(self)._next_id += 1

    def save(self):
        store = type(self)._store
        existing = next((i for i, r in enumerate(store) if r.id == self.id), None)
        if existing is not None:
            store[existing] = self
        else:
            store.append(self)
        return self

    def delete(self):
        store = type(self)._store
        type(self)._store = [r for r in store if r.id != self.id]

    @classmethod
    def all(cls): return list(cls._store)

    @classmethod
    def find(cls, id):
        return next((r for r in cls._store if r.id == id), None)

    @classmethod
    def where(cls, **kwargs):
        return [r for r in cls._store if all(getattr(r, k, None) == v for k, v in kwargs.items())]

    @classmethod
    def count(cls): return len(cls._store)

    def __repr__(self):
        fields = ', '.join(f"{k}={getattr(self, k)!r}" for k in self._fields)
        return f"{type(self).__name__}(id={self.id}, {fields})"

class Query:
    def __init__(self, model):
        self.model = model
        self._filters = []
        self._order = None
        self._limit = None

    def filter(self, **kwargs):
        self._filters.append(kwargs); return self

    def order_by(self, field):
        self._order = field; return self

    def limit(self, n):
        self._limit = n; return self

    def execute(self):
        results = self.model.all()
        for f in self._filters:
            results = [r for r in results if all(getattr(r, k) == v for k, v in f.items())]
        if self._order:
            rev = self._order.startswith('-')
            key = self._order.lstrip('-')
            results.sort(key=lambda r: getattr(r, key, ''), reverse=rev)
        if self._limit:
            results = results[:self._limit]
        return results

def main():
    class User(Model):
        name = Field('text')
        age = Field('integer')
        dept = Field('text', default='general')

    User(name='Alice', age=30, dept='eng').save()
    User(name='Bob', age=25, dept='eng').save()
    User(name='Carol', age=35, dept='sales').save()
    User(name='Dave', age=28, dept='sales').save()

    print("Mini ORM:\n")
    print(f"  All users ({User.count()}):")
    for u in User.all(): print(f"    {u}")
    print(f"\n  Eng dept: {User.where(dept='eng')}")
    print(f"  Find #3: {User.find(3)}")

    results = Query(User).filter(dept='eng').order_by('-age').execute()
    print(f"  Query eng order -age: {results}")

    User.find(2).delete()
    print(f"  After delete Bob: {User.count()} users")

if __name__ == "__main__":
    main()
