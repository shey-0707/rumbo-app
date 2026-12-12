"""Fake Firestore reproduces the SDK contract: Transaction.get is an iterator."""
import pytest
from app import store

class Snapshot:
    def __init__(self, value): self.value=value; self.exists=value is not None
    def to_dict(self): return self.value

class Ref:
    def __init__(self, fs, path): self.fs=fs; self.path=path
    def collection(self, name): return Ref(self.fs,self.path+'/'+name)
    def document(self, name): return Ref(self.fs,self.path+'/'+name)
    def get(self, transaction=None):
        assert transaction is not None
        assert not transaction.written, 'Reads must precede writes'
        return Snapshot(self.fs.data.get(self.path))

class Transaction:
    def __init__(self, fs): self.fs=fs; self.written=False
    def get(self, ref): return iter([ref.get(transaction=self)])
    def set(self, ref, value): self.written=True; self.fs.data[ref.path]=value
    def create(self, ref, value):
        assert ref.path not in self.fs.data
        self.set(ref,value)
    def delete(self, ref): self.written=True; self.fs.data.pop(ref.path,None)

class FakeFS:
    def __init__(self): self.data={}
    def collection(self,name): return Ref(self,name)
    def transaction(self): return Transaction(self)
    @staticmethod
    def transactional(f): return f

@pytest.fixture
def db():
    db=store.Firestore.__new__(store.Firestore)
    db.fs=FakeFS();db.firestore=db.fs;db.TAM_PARTE=20
    return db

def test_firestore_read_write_conflict_and_shrink(db):
    assert db.leer_datos('a')==(0,{'c':[]})
    data={'c':[{'id':1,'apuntes':['áéíóú', 'estadística']}]}
    assert db.escribir_datos('a',0,data)==1
    assert db.leer_datos('a')==(1,data)
    assert db.leer_datos('b')==(0,{'c':[]})
    with pytest.raises(store.Conflicto) as exc: db.escribir_datos('a',0,{'c':[]})
    assert exc.value.datos==data
    assert db.escribir_datos('a',1,{'c':[]})==2
    assert db.leer_datos('a')==(2,{'c':[]})
    assert 'rumbo_datos/a/partes/0001' not in db.fs.data

def test_firestore_registration_transaction(db):
    db.usuario_por_correo=lambda correo:None
    assert db.crear_usuario('a','a@example.com','s','h',{})
    assert not db.crear_usuario('b','a@example.com','s','h',{})

def test_missing_chunk_does_not_replace_data(db):
    db.escribir_datos('a',0,{'c':[{'id':1,'apuntes':['ejemplo']}]})
    del db.fs.data['rumbo_datos/a/partes/0000']
    with pytest.raises(RuntimeError): db.leer_datos('a')
    with pytest.raises(RuntimeError): db.escribir_datos('a',0,{'c':[]})
