import sqlite3, json
from pathlib import Path

class EventStore:
    def __init__(self,path):
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path,check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,ts TEXT,kind TEXT,symbol TEXT,payload TEXT)")
        self.db.commit()
    def write(self,ts,kind,symbol,payload):
        self.db.execute("INSERT INTO events(ts,kind,symbol,payload) VALUES(?,?,?,?)",
                        (ts,kind,symbol,json.dumps(payload,default=str)))
        self.db.commit()
    def close(self): self.db.close()
