import tkinter as tk
from tkinter import scrolledtext, ttk, messagebox, simpledialog, filedialog
import threading
import speech_recognition as sr
import openai
import sqlalchemy
from sqlalchemy import create_engine, Column, Integer, String, Text, MetaData, Table
from sqlalchemy.orm import declarative_base, sessionmaker
from langchain.agents import initialize_agent, Tool
from langchain_openai import OpenAI as LangChainOpenAI
import os
import json
import csv
import pandas as pd
from datetime import datetime
from langchain.tools import Tool as LC_Tool
import queue
from functools import partial
import bcrypt
from dotenv import load_dotenv
import re
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table as RLTable, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import io
from PIL import Image as PILImage

try:
    import tkinterdnd2 as tkdnd
    DND_AVAILABLE = True
except ImportError:
    print("Warning: tkinterdnd2 not available. Drag and drop will be disabled.")
    DND_AVAILABLE = False
    class DummyDnD:
        class TkinterDnD:
            class Tk:
                def __init__(self, *args, **kwargs):
                    self._tk = tk.Tk(*args, **kwargs)
                def __getattr__(self, name):
                    return getattr(self._tk, name)
    tkdnd = DummyDnD()

# --- Učitavanje API ključeva iz config.env fajla ---
load_dotenv("config.env")
print(os.getenv("OPENROUTER_API_KEY"))
print(os.getenv("LANGCHAIN_API_KEY"))
print(os.getenv("DB_USER"))
print(os.getenv("DB_PASS"))
print(os.getenv("DB_HOST"))
print(os.getenv("DB_PORT"))
print(os.getenv("DB_NAME"))

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")

if not OPENROUTER_API_KEY or not LANGCHAIN_API_KEY:
    raise ValueError("API ključevi nisu pronađeni u .env fajlu!")

# --- GLOBALNE VARIJABLE ---
current_user_id = "default"
root = None
login_window = None
ui_queue = queue.Queue()
RESULTS_DIR = "query_results"
CHAT_HISTORY_DIR = "chat_history"
USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")
os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(CHAT_HISTORY_DIR, exist_ok=True)

# Globalne varijable za grafikone
current_chart_fig = None
current_chart_data = None
current_chart_info = None

# --- OpenAI klijent ---
openai.api_base = "https://openrouter.ai/api/v1"
openai.api_key = OPENROUTER_API_KEY

# --- LangChain agent ---
llm = LangChainOpenAI(openai_api_key=LANGCHAIN_API_KEY)

# --- DATABASE SETUP ---
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "postgres")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "langchain_chat")
DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = None
SessionLocal = None
Base = declarative_base()

def get_engine():
    """Vraća engine za bazu podataka, sa ponovnim pokušajima ako konekcija ne uspe."""
    global engine, SessionLocal
    if engine is None:
        for attempt in range(3):  # Pokušaj 3 puta
            try:
                engine = create_engine(DATABASE_URL, echo=False)
                SessionLocal = sessionmaker(bind=engine)
                with engine.connect() as conn:
                    conn.execute(sqlalchemy.text("SELECT 1"))
                print("Database connection successful")
                return engine
            except Exception as e:
                print(f"Greška pri kreiranju engine-a (pokušaj {attempt + 1}/3): {e}")
                if attempt == 2:
                    print("Application will run without database functionality")
                    return None
    return engine

def get_session():
    """Vraća sesiju za bazu podataka."""
    if SessionLocal is None:
        get_engine()
    return SessionLocal() if SessionLocal else None

# --- UI FUNKCIJE ---
def process_ui_queue():
    """Obrada UI ažuriranja iz reda."""
    try:
        while not ui_queue.empty():
            callback = ui_queue.get_nowait()
            if callable(callback):
                callback()
    except queue.Empty:
        pass
    except Exception as e:
        print(f"Greška u process_ui_queue: {e}")
    finally:
        if root and root.winfo_exists():
            try:
                root.after(100, process_ui_queue)
            except Exception as e:
                print(f"Greška pri zakazivanju process_ui_queue: {e}")

def show_success_message(title, message):
    """Prikazuje poruku o uspehu."""
    messagebox.showinfo(title, message)

def show_info_message(title, message):
    """Prikazuje informativnu poruku."""
    messagebox.showinfo(title, message)

# --- PARSIRANJE INPUTA ---
def parse_input(input_text, required_fields):
    """Generički parser za input tekst. Vraća rečnik sa parsiranim vrednostima."""
    try:
        result = {}
        for field in required_fields:
            pattern = rf'{field}:\s*["\']?([^"\',]+)["\']?'
            match = re.search(pattern, input_text)
            if not match:
                return None, f"Greška: Nedostaje polje '{field}'."
            result[field] = match.group(1).strip()
        return result, None
    except Exception as e:
        return None, f"Greška u parsiranju: {e}"

# --- WRAPPER FUNKCIJE ZA ALATE ---
def add_magacin_wrapper(input_text):
    """Dodaje magacin u bazu."""
    fields, error = parse_input(input_text, ["naziv", "adresa"])
    if error:
        return error
    result = add_magacin(fields["naziv"], fields["adresa"])
    save_query_result(f"Add magacin: {fields['naziv']}", result, current_user_id)
    return result

def add_komitent_wrapper(input_text):
    """Dodaje komitenta u bazu."""
    fields, error = parse_input(input_text, ["naziv", "pib"])
    if error:
        return error
    result = add_komitent(fields["naziv"], fields["pib"])
    save_query_result(f"Add komitent: {fields['naziv']}", result, current_user_id)
    return result

def add_roba_wrapper(input_text):
    """Dodaje robu u bazu."""
    fields, error = parse_input(input_text, ["naziv"])
    if error:
        return error
    result = add_roba(fields["naziv"])
    save_query_result(f"Add roba: {fields['naziv']}", result, current_user_id)
    return result

def get_kupovine_wrapper(input_text):
    """Vraća kupovine za komitenta po PIB-u i datumu."""
    fields, error = parse_input(input_text, ["pib", "datum"])
    if error:
        return error
    return get_kupovine_za_komitenta_pib_i_datum(fields["pib"], fields["datum"])

# --- ČUVANJE REZULTATA I CHAT ISTORIJE ---
def save_query_result(query, result, user_id="default"):
    """Čuva rezultat upita u fajl."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(RESULTS_DIR, f"query_result_{user_id}_{timestamp}.txt")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"Upit: {query}\nRezultat: {result}\nVreme: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

def save_chat_message(user_id, role, message, timestamp=None):
    """Čuva chat poruku u JSON fajl."""
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    chat_file = os.path.join(CHAT_HISTORY_DIR, f"chat_{user_id}.json")
    messages = []
    if os.path.exists(chat_file):
        try:
            with open(chat_file, "r", encoding="utf-8") as f:
                messages = json.load(f)
        except:
            messages = []
    messages.append({"role": role, "content": message, "timestamp": timestamp})
    with open(chat_file, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

def load_chat_history(user_id):
    """Učitava chat istoriju za korisnika."""
    chat_file = os.path.join(CHAT_HISTORY_DIR, f"chat_{user_id}.json")
    if os.path.exists(chat_file):
        try:
            with open(chat_file, "r", encoding="utf-8") as f:
                messages = json.load(f)
                return "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages[-10:]])
        except:
            return "Nema chat istorije."
    return "Nema chat istorije."

def get_user_query_results(user_id="default"):
    """Vraća sačuvane rezultate upita za korisnika."""
    results = []
    for filename in os.listdir(RESULTS_DIR):
        if filename.startswith(f"query_result_{user_id}_"):
            with open(os.path.join(RESULTS_DIR, filename), "r", encoding="utf-8") as f:
                results.append(f.read())
    return "\n\n".join(results[-5:]) if results else "Nema sačuvanih rezultata."

# --- DATABASE FUNKCIJE ---
def add_magacin(naziv, adresa):
    """Dodaje novi magacin u bazu."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        magacin = Magacin(naziv=naziv, adresa=adresa)
        session.add(magacin)
        session.commit()
        return f"Uspešno dodat magacin: {naziv}"
    except Exception as e:
        session.rollback()
        return f"Greška pri dodavanju magacina: {e}"
    finally:
        session.close()

def add_roba(naziv):
    """Dodaje novu robu u bazu."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        roba = Roba(naziv=naziv)
        session.add(roba)
        session.commit()
        return f"Uspešno dodana roba: {naziv}"
    except Exception as e:
        session.rollback()
        return f"Greška pri dodavanju robe: {e}"
    finally:
        session.close()

def add_komitent(naziv, pib):
    """Dodaje novog komitenta u bazu."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        komitent = Komitent(naziv=naziv, pib=pib)
        session.add(komitent)
        session.commit()
        return f"Uspešno dodat komitent: {naziv}"
    except Exception as e:
        session.rollback()
        return f"Greška pri dodavanju komitenta: {e}"
    finally:
        session.close()

def list_magacini(input_text=""):
    """Vraća listu svih magacina."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        magacini = session.query(Magacin).all()
        result = "Magacini:\n" + "\n".join([f"- {m.naziv} ({m.adresa})" for m in magacini])
        return result if magacini else "Nema magacina."
    except Exception as e:
        return f"Greška pri učitavanju magacina: {e}"
    finally:
        session.close()

def list_roba(input_text=""):
    """Vraća listu sve robe."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        roba_list = session.query(Roba).all()
        result = "Roba:\n" + "\n".join([f"- {r.naziv}" for r in roba_list])
        return result if roba_list else "Nema robe."
    except Exception as e:
        return f"Greška pri učitavanju robe: {e}"
    finally:
        session.close()

def list_komitenti(input_text=""):
    """Vraća listu svih komitenata."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        komitenti = session.query(Komitent).all()
        result = "Komitenti:\n" + "\n".join([f"- {k.naziv} (PIB: {k.pib})" for k in komitenti])
        return result if komitenti else "Nema komitenata."
    except Exception as e:
        return f"Greška pri učitavanju komitenata: {e}"
    finally:
        session.close()

def get_kupovine_za_komitenta_pib_i_datum(pib, datum):
    """Vraća kupovine za komitenta po PIB-u i datumu."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        komitent = session.query(Komitent).filter(Komitent.pib == pib).first()
        if not komitent:
            return f"Komitent sa PIB-om {pib} nije pronađen."
        prodaje = session.query(ProdajaZapis).filter(
            ProdajaZapis.komitent_id == komitent.id,
            ProdajaZapis.datum == datum
        ).all()
        if not prodaje:
            return f"Nema prodaja za komitenta {komitent.naziv} na datum {datum}."
        result = f"Prodaje za komitenta {komitent.naziv} (PIB: {pib}) na datum {datum}:\n"
        result += "\n".join([f"- Prodaja ID: {p.id}, Količina: {p.kolicina}" for p in prodaje])
        return result
    except Exception as e:
        return f"Greška pri učitavanju prodaja: {e}"
    finally:
        session.close()

def get_table_info(table_name):
    """Vraća informacije o tabeli."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        table = metadata.tables[table_name]
        columns = [col.name for col in table.columns]
        session = get_session()
        row_count = session.execute(table.select()).rowcount if session else "N/A"
        session.close()
        return f"Tabela '{table_name}' ima {len(columns)} kolona: {columns}, broj redova: {row_count}"
    except Exception as e:
        return f"Greška pri dobavljanju informacija o tabeli: {str(e)}"

def list_all_tables():
    """Vraća listu svih tabela u bazi."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        return list(metadata.tables.keys())
    except Exception as e:
        return f"Greška pri dobavljanju liste tabela: {str(e)}"

def query_dynamic_table(table_name, limit=10):
    """Vraća podatke iz tabele sa ograničenjem."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        table = metadata.tables[table_name]
        session = get_session()
        if not session:
            return "Greška: Nema konekcije sa bazom podataka!"
        result = session.execute(table.select().limit(limit)).fetchall()
        columns = [col.name for col in table.columns]
        session.close()
        return [dict(zip(columns, row)) for row in result]
    except Exception as e:
        return f"Greška pri upitu tabele: {str(e)}"

def update_table_record(table_name, record_id, column_name, new_value):
    """Ažurira polje u tabeli."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        table = metadata.tables[table_name]
        if column_name not in [col.name for col in table.columns]:
            return f"Kolona '{column_name}' ne postoji u tabeli '{table_name}'!"
        if 'id' not in [col.name for col in table.columns]:
            return f"Tabela '{table_name}' nema id kolonu!"
        session = get_session()
        if not session:
            return "Greška: Nema konekcije sa bazom podataka!"
        result = session.execute(
            table.update().where(table.c.id == record_id).values(**{column_name: new_value})
        )
        if result.rowcount == 0:
            return f"Zapis sa ID {record_id} nije pronađen u tabeli '{table_name}'!"
        session.commit()
        return f"Uspešno ažuriran zapis sa ID {record_id} u tabeli '{table_name}'"
    except Exception as e:
        session.rollback()
        return f"Greška pri ažuriranju zapisa: {str(e)}"
    finally:
        session.close()

def delete_table_record(table_name, record_id):
    """Briše red iz tabele."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        table = metadata.tables[table_name]
        if 'id' not in [col.name for col in table.columns]:
            return f"Tabela '{table_name}' nema id kolonu!"
        session = get_session()
        if not session:
            return "Greška: Nema konekcije sa bazom podataka!"
        result = session.execute(table.delete().where(table.c.id == record_id))
        if result.rowcount == 0:
            return f"Zapis sa ID {record_id} nije pronađen u tabeli '{table_name}'!"
        session.commit()
        return f"Uspešno obrisan zapis sa ID {record_id} iz tabele '{table_name}'"
    except Exception as e:
        session.rollback()
        return f"Greška pri brisanju zapisa: {str(e)}"
    finally:
        session.close()

def insert_table_record(table_name, values_dict):
    """Dodaje novi zapis u tabelu."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        table = metadata.tables[table_name]
        table_columns = [col.name for col in table.columns]
        for col_name in values_dict.keys():
            if col_name not in table_columns:
                return f"Kolona '{col_name}' ne postoji u tabeli '{table_name}'!"
        if 'id' in values_dict:
            del values_dict['id']
        session = get_session()
        if not session:
            return "Greška: Nema konekcije sa bazom podataka!"
        result = session.execute(table.insert().values(**values_dict))
        session.commit()
        new_id = result.inserted_primary_key[0] if result.inserted_primary_key else "N/A"
        return f"Novi zapis dodan u tabelu '{table_name}' sa ID {new_id}. Vrednosti: {values_dict}"
    except Exception as e:
        session.rollback()
        return f"Greška pri dodavanju zapisa: {str(e)}"
    finally:
        session.close()

def create_tables():
    """Kreira tabele u bazi ako ne postoje."""
    engine = get_engine()
    if engine:
        try:
            Base.metadata.create_all(bind=engine)
            print("Database tables created successfully")
        except Exception as e:
            print(f"Warning: Could not create database tables: {e}")

# --- FAJLOVI I SNAPSHOT-OVI ---
def save_to_file(filename, content):
    """Čuva sadržaj u fajl."""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)

def read_from_file(filename):
    """Čita sadržaj iz fajla."""
    with open(filename, "r", encoding="utf-8") as f:
        return f.read()

SNAPSHOT_DIR = "db_snapshots"
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

def save_db_snapshot():
    """Čuva snapshot baze podataka."""
    session = get_session()
    if not session:
        return None
    try:
        docs = session.query(Document).all()
        data = [{"id": d.id, "title": d.title, "content": d.content} for d in docs]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(SNAPSHOT_DIR, f"snapshot_{timestamp}.json")
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return filename
    finally:
        session.close()

def list_db_snapshots():
    """Vraća listu snapshot-ova."""
    files = [f for f in os.listdir(SNAPSHOT_DIR) if f.startswith("snapshot_") and f.endswith(".json")]
    files.sort(reverse=True)
    return files

def restore_db_snapshot(snapshot_file):
    """Vraća bazu iz snapshot-a."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        with open(os.path.join(SNAPSHOT_DIR, snapshot_file), "r", encoding="utf-8") as f:
            data = json.load(f)
        session.query(Document).delete()
        for d in data:
            doc = Document(id=d["id"], title=d["title"], content=d["content"])
            session.add(doc)
        session.commit()
        return f"Snapshot '{snapshot_file}' uspešno vraćen."
    except Exception as e:
        session.rollback()
        return f"Greška pri vraćanju snapshot-a: {e}"
    finally:
        session.close()

# --- CRUD ZA DOKUMENTE ---
def add_document(title, content):
    """Dodaje dokument u bazu."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        doc = Document(title=title, content=content)
        session.add(doc)
        session.commit()
        return f"Dokument '{title}' dodat."
    except Exception as e:
        session.rollback()
        return f"Greška pri dodavanju dokumenta: {e}"
    finally:
        session.close()

def get_documents():
    """Vraća sve dokumente iz baze."""
    session = get_session()
    if not session:
        return []
    try:
        docs = session.query(Document).all()
        return [{"id": d.id, "title": d.title, "content": d.content} for d in docs]
    finally:
        session.close()

def update_document(doc_id, new_content):
    """Ažurira dokument."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        doc = session.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.content = new_content
            session.commit()
            return f"Dokument sa ID {doc_id} ažuriran."
        return f"Dokument sa ID {doc_id} nije pronađen."
    except Exception as e:
        session.rollback()
        return f"Greška pri ažuriranju dokumenta: {e}"
    finally:
        session.close()

def delete_document(doc_id):
    """Briše dokument."""
    session = get_session()
    if not session:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        doc = session.query(Document).filter(Document.id == doc_id).first()
        if doc:
            session.delete(doc)
            session.commit()
            return f"Dokument sa ID {doc_id} obrisan."
        return f"Dokument sa ID {doc_id} nije pronađen."
    except Exception as e:
        session.rollback()
        return f"Greška pri brisanju dokumenta: {e}"
    finally:
        session.close()

def process_csv_file(file_path):
    """Obrada CSV fajla."""
    try:
        df = pd.read_csv(file_path)
        return f"CSV file processed successfully. Shape: {df.shape}\nColumns: {list(df.columns)}\nFirst 5 rows:\n{df.head().to_string()}"
    except Exception as e:
        return f"Error processing CSV file: {e}"

def create_magacioneri_table():
    """Kreira tabelu za magacionere."""
    engine = get_engine()
    if not engine:
        return "Greška: Nema konekcije sa bazom podataka!"
    try:
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS magacioneri (
            id SERIAL PRIMARY KEY,
            naziv_magacionera VARCHAR(255) NOT NULL,
            datum_prijave DATE,
            mesecna_plata DECIMAL(10,2),
            sifra_magacina VARCHAR(50)
        );
        """
        with engine.connect() as connection:
            connection.execute(sqlalchemy.text(create_table_sql))
            connection.commit()
        return "Tabela 'magacioneri' uspešno kreirana sa kolonama: id, naziv_magacionera, datum_prijave, mesecna_plata, sifra_magacina"
    except Exception as e:
        return f"Greška pri kreiranju tabele: {str(e)}"

# --- WRAPPER FUNKCIJE ZA ALATE ---
def save_to_file_wrapper(input_text):
    """Čuva sadržaj u fajl."""
    fields, error = parse_input(input_text, ["filename", "content"])
    if error:
        return error
    try:
        save_to_file(fields["filename"], fields["content"])
        return f"Sadržaj sačuvan u fajl: {fields['filename']}"
    except Exception as e:
        return f"Greška pri čuvanju fajla: {e}"

def read_from_file_wrapper(input_text):
    """Učitava sadržaj iz fajla."""
    fields, error = parse_input(input_text, ["filename"])
    if error:
        return error
    try:
        content = read_from_file(fields["filename"])
        return f"Sadržaj fajla {fields['filename']}:\n{content}"
    except Exception as e:
        return f"Greška pri učitavanju fajla: {e}"

def add_document_wrapper(input_text):
    """Dodaje dokument u bazu."""
    fields, error = parse_input(input_text, ["title", "content"])
    if error:
        return error
    result = add_document(fields["title"], fields["content"])
    save_query_result(f"Add document: {fields['title']}", result, current_user_id)
    return result

def get_documents_wrapper(input_text):
    """Vraća sve dokumente."""
    try:
        documents = get_documents()
        if documents:
            return "Dokumenti:\n" + "\n".join([f"- ID: {doc['id']}, Title: {doc['title']}" for doc in documents])
        return "Nema dokumenata u bazi."
    except Exception as e:
        return f"Greška pri učitavanju dokumenata: {e}"

def save_db_snapshot_wrapper(input_text):
    """Čuva snapshot baze."""
    try:
        filename = save_db_snapshot()
        return f"Snapshot baze sačuvan: {filename}" if filename else "Greška pri čuvanju snapshot-a"
    except Exception as e:
        return f"Greška pri čuvanju snapshot-a: {e}"

def list_db_snapshots_wrapper(input_text):
    """Vraća listu snapshot-ova."""
    try:
        snapshots = list_db_snapshots()
        return "Dostupni snapshot-ovi:\n" + "\n".join([f"- {s}" for s in snapshots]) if snapshots else "Nema dostupnih snapshot-ova."
    except Exception as e:
        return f"Greška pri učitavanju snapshot-ova: {e}"

def get_table_info_wrapper(input_text):
    """Vraća informacije o tabeli."""
    fields, error = parse_input(input_text, ["table_name"])
    if error:
        return error
    result = get_table_info(fields["table_name"])
    save_query_result(f"Table info: {fields['table_name']}", result, current_user_id)
    return result

def list_all_tables_wrapper(input_text):
    """Vraća listu svih tabela."""
    try:
        tables = list_all_tables()
        return "Tabele u bazi:\n" + "\n".join([f"- {t}" for t in tables]) if isinstance(tables, list) else tables
    except Exception as e:
        return f"Greška pri učitavanju tabela: {e}"

def query_dynamic_table_wrapper(input_text):
    """Vraća podatke iz tabele."""
    fields, error = parse_input(input_text, ["table_name"])
    limit = 10
    if not error and "limit:" in input_text:
        try:
            limit = int(re.search(r'limit:\s*(\d+)', input_text).group(1))
        except:
            pass
    if error:
        return error
    result = query_dynamic_table(fields["table_name"], limit)
    if isinstance(result, list):
        return f"Podaci iz tabele '{fields['table_name']}' (limit: {limit}):\n" + "\n".join([f"- {row}" for row in result]) if result else f"Nema podataka u tabeli '{fields['table_name']}'"
    return result

def create_magacioneri_table_wrapper(input_text):
    """Kreira tabelu za magacionere."""
    return create_magacioneri_table()

# --- DATABASE MODELI ---
class Magacin(Base):
    __tablename__ = "magacin"
    id = Column(Integer, primary_key=True, index=True)
    naziv = Column(String(255), unique=True)
    adresa = Column(String(255))

class Roba(Base):
    __tablename__ = "roba"
    id = Column(Integer, primary_key=True, index=True)
    naziv = Column(String(255), unique=True)

class Komitent(Base):
    __tablename__ = "komitent"
    id = Column(Integer, primary_key=True, index=True)
    naziv = Column(String(255), unique=True)
    pib = Column(String(32), unique=True)

class ProdajaZapis(Base):
    __tablename__ = "prodaja_zapis"
    id = Column(Integer, primary_key=True, index=True)
    magacin_id = Column(Integer)
    roba_id = Column(Integer)
    kolicina = Column(Integer)
    komitent_id = Column(Integer)
    datum = Column(String(32))

class Magacioner(Base):
    __tablename__ = "magacioner"
    id = Column(Integer, primary_key=True, index=True)
    naziv = Column(String(255), unique=True)

class Vozac(Base):
    __tablename__ = "vozac"
    id = Column(Integer, primary_key=True, index=True)
    naziv = Column(String(255), unique=True)

class Vozilo(Base):
    __tablename__ = "vozilo"
    id = Column(Integer, primary_key=True, index=True)
    naziv = Column(String(255), unique=True)

class LagerZapis(Base):
    __tablename__ = "lager_zapis"
    id = Column(Integer, primary_key=True, index=True)
    magacin_id = Column(Integer)
    roba_id = Column(Integer)
    kolicina = Column(Integer)
    komitent_id = Column(Integer)
    magacioner_id = Column(Integer)
    vozac_id = Column(Integer)
    vozilo_id = Column(Integer)
    datum = Column(String(32))

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255))
    content = Column(Text)

# --- CHARTING FUNCTIONS ---
def convert_date_columns(data):
    """Konvertuje kolone sa datumima u numeričke vrednosti za crtanje grafikona."""
    try:
        data_copy = data.copy()
        
        for column in data_copy.columns:
            # Proveri da li kolona sadrži datume
            sample_values = data_copy[column].dropna().head(10)
            
            # Različiti formati datuma koji se mogu naći
            date_patterns = [
                r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
                r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
                r'\d{2}-\d{2}-\d{4}',  # MM-DD-YYYY
                r'\d{2}\.\d{2}\.\d{4}', # MM.DD.YYYY
                r'\d{4}/\d{2}/\d{2}',  # YYYY/MM/DD
            ]
            
            is_date_column = False
            for pattern in date_patterns:
                if sample_values.astype(str).str.match(pattern).any():
                    is_date_column = True
                    break
            
            if is_date_column:
                # Pokušaj da konvertuješ u datetime
                try:
                    # Pokušaj različite formate
                    for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y', '%m-%d-%Y', '%d.%m.%Y', '%Y/%m/%d']:
                        try:
                            data_copy[column] = pd.to_datetime(data_copy[column], format=fmt, errors='coerce')
                            break
                        except:
                            continue
                    
                    # Ako je uspešno konvertovano, pretvori u numeričku vrednost (broj dana od 1970)
                    if pd.api.types.is_datetime64_any_dtype(data_copy[column]):
                        try:
                            # Koristi timestamp umesto toordinal za bolju kompatibilnost
                            # Prvo ukloni NaT vrednosti
                            clean_dates = data_copy[column].dropna()
                            if len(clean_dates) > 0:
                                # Konvertuj u timestamp (sekunde od 1970)
                                timestamps = clean_dates.dt.timestamp()
                                # Zameni originalne vrednosti sa timestamp-ovima
                                data_copy.loc[clean_dates.index, column] = timestamps
                                print(f"Konvertovana kolona '{column}' u numeričku vrednost za crtanje")
                            else:
                                print(f"Kolumna '{column}' nema validnih datuma")
                        except Exception as e:
                            print(f"Greška pri konverziji timestamp-a za kolonu '{column}': {e}")
                            # Pokušaj alternativnu metodu - broj dana od 1970
                            try:
                                clean_dates = data_copy[column].dropna()
                                if len(clean_dates) > 0:
                                    # Koristi days since epoch
                                    days_since_epoch = (clean_dates - pd.Timestamp('1970-01-01')).dt.days
                                    data_copy.loc[clean_dates.index, column] = days_since_epoch
                                    print(f"Konvertovana kolona '{column}' u broj dana od 1970")
                            except Exception as e2:
                                print(f"Greška pri alternativnoj konverziji za kolonu '{column}': {e2}")
                except Exception as e:
                    print(f"Greška pri konverziji kolone '{column}': {e}")
        
        return data_copy
    except Exception as e:
        print(f"Greška pri konverziji datuma: {e}")
        return data

def get_table_data_for_charts(table_name, limit=100):
    """Dohvata podatke iz tabele za kreiranje grafika."""
    try:
        engine = get_engine()
        if not engine:
            return None, "Baza podataka nije dostupna"
        
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return None, f"Tabela '{table_name}' ne postoji"
        
        table = metadata.tables[table_name]
        session = get_session()
        if not session:
            return None, "Baza podataka nije dostupna"
        
        result = session.execute(table.select().limit(limit)).fetchall()
        session.close()
        
        columns = [col.name for col in table.columns]
        df = pd.DataFrame(result, columns=columns)
        
        # Konvertuj datume u numeričke vrednosti za crtanje grafikona
        df = convert_date_columns(df)
        
        return df, None
    except Exception as e:
        return None, str(e)

def create_pie_chart(data, x_column, y_column=None, title="Pie Chart"):
    """Kreira pie chart."""
    try:
        fig, ax = plt.subplots(figsize=(8, 6))
        
        if y_column:
            # Ako je y_column specificiran, koristi ga za vrednosti
            values = data[y_column].values
            labels = data[x_column].values
        else:
            # Inače, broji pojavljivanja x_column vrednosti
            value_counts = data[x_column].value_counts()
            labels = value_counts.index
            values = value_counts.values
        
        ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
        ax.set_title(title)
        ax.axis('equal')
        
        return fig
    except Exception as e:
        return None

def create_bar_chart(data, x_column, y_column, title="Bar Chart"):
    """Kreira bar chart."""
    try:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Proveri da li su kolone numeričke
        x_numeric = pd.api.types.is_numeric_dtype(data[x_column])
        y_numeric = pd.api.types.is_numeric_dtype(data[y_column]) if y_column else False
        
        if y_column:
            if y_numeric:
                # Obe kolone su numeričke - direktno crtanje
                if x_numeric:
                    # Numerički X i Y - može se crtati direktno
                    ax.bar(data[x_column], data[y_column])
                    ax.set_xlabel(x_column)
                    ax.set_ylabel(y_column)
                else:
                    # Kategorički X, numerički Y
                    sns.barplot(data=data, x=x_column, y=y_column, ax=ax)
            else:
                # Y nije numerički - broji pojavljivanja
                value_counts = data[y_column].value_counts()
                plot_data = pd.DataFrame({x_column: value_counts.index, 'count': value_counts.values})
                sns.barplot(data=plot_data, x=x_column, y='count', ax=ax)
                ax.set_ylabel('Broj pojavljivanja')
        else:
            # Nema Y kolone - broji pojavljivanja X kolone
            value_counts = data[x_column].value_counts()
            plot_data = pd.DataFrame({x_column: value_counts.index, 'count': value_counts.values})
            sns.barplot(data=plot_data, x=x_column, y='count', ax=ax)
            ax.set_ylabel('Broj pojavljivanja')
        
        ax.set_title(title)
        ax.tick_params(axis='x', rotation=45)
        
        return fig
    except Exception as e:
        print(f"Greška pri kreiranju bar chart-a: {e}")
        return None

def create_histogram(data, column, bins=10, title="Histogram"):
    """Kreira histogram."""
    try:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        if pd.api.types.is_numeric_dtype(data[column]):
            ax.hist(data[column].dropna(), bins=bins, edgecolor='black', alpha=0.7)
            ax.set_title(title)
            ax.set_xlabel(column)
            ax.set_ylabel('Frekvencija')
            
            # Dodaj grid za bolju čitljivost
            ax.grid(True, alpha=0.3)
        else:
            # Ako kolona nije numerička, prikaži grešku
            ax.text(0.5, 0.5, f"Kolumna '{column}' nije numerička", 
                   ha='center', va='center', transform=ax.transAxes, fontsize=12)
            ax.set_title("Greška: Kolumna nije numerička")
        
        return fig
    except Exception as e:
        print(f"Greška pri kreiranju histogram-a: {e}")
        return None

def create_scatter_plot(data, x_column, y_column, title="Scatter Plot"):
    """Kreira scatter plot."""
    try:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Proveri da li su kolone numeričke
        x_numeric = pd.api.types.is_numeric_dtype(data[x_column])
        y_numeric = pd.api.types.is_numeric_dtype(data[y_column])
        
        if x_numeric and y_numeric:
            ax.scatter(data[x_column], data[y_column], alpha=0.6, s=50)
            ax.set_title(title)
            ax.set_xlabel(x_column)
            ax.set_ylabel(y_column)
            
            # Dodaj grid za bolju čitljivost
            ax.grid(True, alpha=0.3)
        else:
            # Ako kolone nisu numeričke, prikaži grešku
            error_msg = f"Kolumne '{x_column}' i '{y_column}' moraju biti numeričke"
            if not x_numeric:
                error_msg += f"\n'{x_column}' nije numerička"
            if not y_numeric:
                error_msg += f"\n'{y_column}' nije numerička"
            
            ax.text(0.5, 0.5, error_msg, 
                   ha='center', va='center', transform=ax.transAxes, fontsize=12)
            ax.set_title("Greška: Kolumne moraju biti numeričke")
        
        return fig
    except Exception as e:
        print(f"Greška pri kreiranju scatter plot-a: {e}")
        return None

def create_line_chart(data, x_column, y_column, title="Line Chart"):
    """Kreira line chart."""
    try:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Proveri da li su kolone numeričke
        x_numeric = pd.api.types.is_numeric_dtype(data[x_column])
        y_numeric = pd.api.types.is_numeric_dtype(data[y_column])
        
        if x_numeric and y_numeric:
            # Sortiraj podatke po x koloni
            sorted_data = data.sort_values(x_column)
            ax.plot(sorted_data[x_column], sorted_data[y_column], marker='o', linewidth=2, markersize=4)
            ax.set_title(title)
            ax.set_xlabel(x_column)
            ax.set_ylabel(y_column)
            
            # Dodaj grid za bolju čitljivost
            ax.grid(True, alpha=0.3)
        else:
            # Ako kolone nisu numeričke, prikaži grešku
            error_msg = f"Kolumne '{x_column}' i '{y_column}' moraju biti numeričke"
            if not x_numeric:
                error_msg += f"\n'{x_column}' nije numerička"
            if not y_numeric:
                error_msg += f"\n'{y_column}' nije numerička"
            
            ax.text(0.5, 0.5, error_msg, 
                   ha='center', va='center', transform=ax.transAxes, fontsize=12)
            ax.set_title("Greška: Kolumne moraju biti numeričke")
        
        return fig
    except Exception as e:
        print(f"Greška pri kreiranju line chart-a: {e}")
        return None

def generate_chart_pdf(fig, table_data, table_name, chart_type, x_column, y_column, title):
    """
    Generiše PDF sa grafikonom i pratećom tabelom.
    
    Args:
        fig: Matplotlib figure objekat
        table_data: Pandas DataFrame sa podacima
        table_name: Naziv tabele
        chart_type: Tip grafikona
        x_column: X kolona
        y_column: Y kolona
        title: Naslov grafikona
    """
    try:
        # Zatraži lokaciju za čuvanje PDF-a
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Sačuvaj PDF sa grafikonom"
        )
        
        if not file_path:
            return False, "Operacija otkazana"
        
        # Kreiraj PDF dokument
        doc = SimpleDocTemplate(file_path, pagesize=A4)
        story = []
        
        # Stilovi
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=20,
            alignment=TA_LEFT,
            textColor=colors.darkgreen
        )
        
        # Naslov dokumenta
        story.append(Paragraph(f"Izveštaj grafikona - {title}", title_style))
        story.append(Spacer(1, 20))
        
        # Informacije o grafikonu
        info_text = f"""
        <b>Informacije o grafikonu:</b><br/>
        Tabela: {table_name}<br/>
        Tip grafikona: {chart_type}<br/>
        X kolona: {x_column}<br/>
        Y kolona: {y_column if y_column else 'N/A'}<br/>
        Datum generisanja: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        story.append(Paragraph(info_text, styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Sačuvaj grafikon kao sliku
        img_buffer = io.BytesIO()
        fig.savefig(img_buffer, format='png', dpi=300, bbox_inches='tight')
        img_buffer.seek(0)
        
        # Dodaj grafikon u PDF
        img = Image(img_buffer, width=6*inch, height=4*inch)
        story.append(img)
        story.append(Spacer(1, 20))
        
        # Dodaj tabelu podataka
        if not table_data.empty:
            story.append(Paragraph("<b>Podaci iz tabele:</b>", subtitle_style))
            story.append(Spacer(1, 10))
            
            # Pripremi podatke za tabelu
            table_data_sample = table_data.head(20)  # Prvih 20 redova
            table_data_list = [list(table_data_sample.columns)]  # Zaglavlje
            for _, row in table_data_sample.iterrows():
                table_data_list.append([str(val) for val in row.values])
            
            # Kreiraj tabelu
            table = RLTable(table_data_list)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            
            story.append(table)
            
            if len(table_data) > 20:
                story.append(Spacer(1, 10))
                story.append(Paragraph(f"<i>Prikazano prvih 20 od {len(table_data)} redova.</i>", styles['Normal']))
        
        # Generiši PDF
        doc.build(story)
        
        return True, f"PDF uspešno sačuvan kao: {file_path}"
        
    except Exception as e:
        return False, f"Greška pri generisanju PDF-a: {str(e)}"

# --- EXCEL-LIKE FUNCTIONS ---
def excel_min(data, column):
    """Vraća minimalnu vrednost iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        min_val = numeric_data.min()
        return f"MIN({column}) = {min_val}"
    except Exception as e:
        return f"Greška pri računanju MIN: {e}"

def excel_max(data, column):
    """Vraća maksimalnu vrednost iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        max_val = numeric_data.max()
        return f"MAX({column}) = {max_val}"
    except Exception as e:
        return f"Greška pri računanju MAX: {e}"

def excel_avg(data, column):
    """Vraća prosečnu vrednost iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        avg_val = numeric_data.mean()
        return f"AVG({column}) = {avg_val:.2f}"
    except Exception as e:
        return f"Greška pri računanju AVG: {e}"

def excel_count(data, column=None):
    """Vraća broj redova ili broj ne-null vrednosti u koloni."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column:
            if column not in df.columns:
                return f"Greška: Kolona '{column}' ne postoji!"
            count_val = df[column].count()
            return f"COUNT({column}) = {count_val}"
        else:
            count_val = len(df)
            return f"COUNT(*) = {count_val}"
    except Exception as e:
        return f"Greška pri računanju COUNT: {e}"

def excel_sum(data, column):
    """Vraća sumu vrednosti iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        sum_val = numeric_data.sum()
        return f"SUM({column}) = {sum_val}"
    except Exception as e:
        return f"Greška pri računanju SUM: {e}"

def excel_power(data, column, exponent):
    """Računa stepen vrednosti iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        power_data = numeric_data ** float(exponent)
        result_df = df.copy()
        result_df[f'{column}_power_{exponent}'] = power_data
        return f"POWER({column}, {exponent}) izračunat. Dodana nova kolona '{column}_power_{exponent}'"
    except Exception as e:
        return f"Greška pri računanju POWER: {e}"

def excel_sqrt(data, column):
    """Računa kvadratni koren vrednosti iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        sqrt_data = np.sqrt(numeric_data)
        result_df = df.copy()
        result_df[f'{column}_sqrt'] = sqrt_data
        return f"SQRT({column}) izračunat. Dodana nova kolona '{column}_sqrt'"
    except Exception as e:
        return f"Greška pri računanju SQRT: {e}"

def excel_round(data, column, decimals=0):
    """Zaokružuje vrednosti iz kolone."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if column not in df.columns:
            return f"Greška: Kolona '{column}' ne postoji!"
        numeric_data = pd.to_numeric(df[column], errors='coerce')
        rounded_data = np.round(numeric_data, decimals)
        result_df = df.copy()
        result_df[f'{column}_rounded'] = rounded_data
        return f"ROUND({column}, {decimals}) izračunat. Dodana nova kolona '{column}_rounded'"
    except Exception as e:
        return f"Greška pri računanju ROUND: {e}"

def excel_concatenate(data, columns, separator=" "):
    """Spaja vrednosti iz više kolona."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        for col in columns:
            if col not in df.columns:
                return f"Greška: Kolona '{col}' ne postoji!"
        concatenated = df[columns].astype(str).agg(separator.join, axis=1)
        result_df = df.copy()
        result_df['concatenated'] = concatenated
        return f"CONCATENATE({', '.join(columns)}) izračunat. Dodana nova kolona 'concatenated'"
    except Exception as e:
        return f"Greška pri računanju CONCATENATE: {e}"

def excel_if_condition(data, condition_column, condition_value, true_value, false_value):
    """Primenjuje IF uslov na kolonu."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if condition_column not in df.columns:
            return f"Greška: Kolona '{condition_column}' ne postoji!"
        
        # Pokušaj da konvertuješ u numeričku vrednost za poređenje
        try:
            condition_val = float(condition_value)
            condition_met = df[condition_column] > condition_val
        except:
            condition_met = df[condition_column] == condition_value
        
        result_df = df.copy()
        result_df['if_result'] = np.where(condition_met, true_value, false_value)
        return f"IF({condition_column} > {condition_value}, {true_value}, {false_value}) izračunat. Dodana nova kolona 'if_result'"
    except Exception as e:
        return f"Greška pri računanju IF: {e}"

def excel_vlookup(data, lookup_column, lookup_value, return_column):
    """Simulira VLOOKUP funkciju."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if lookup_column not in df.columns or return_column not in df.columns:
            return f"Greška: Kolona ne postoji!"
        
        # Pokušaj da pronađeš vrednost
        match = df[df[lookup_column] == lookup_value]
        if len(match) > 0:
            result = match[return_column].iloc[0]
            return f"VLOOKUP({lookup_value}, {lookup_column}, {return_column}) = {result}"
        else:
            return f"VLOOKUP({lookup_value}, {lookup_column}, {return_column}) = N/A (nema podudaranja)"
    except Exception as e:
        return f"Greška pri računanju VLOOKUP: {e}"

def excel_group_by(data, group_column, agg_column, agg_function):
    """Grupiše podatke i primenjuje agregaciju."""
    try:
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data
        if group_column not in df.columns or agg_column not in df.columns:
            return f"Greška: Kolona ne postoji!"
        
        numeric_data = pd.to_numeric(df[agg_column], errors='coerce')
        df_temp = df.copy()
        df_temp[agg_column] = numeric_data
        
        if agg_function.lower() == 'sum':
            result = df_temp.groupby(group_column)[agg_column].sum()
        elif agg_function.lower() == 'avg':
            result = df_temp.groupby(group_column)[agg_column].mean()
        elif agg_function.lower() == 'count':
            result = df_temp.groupby(group_column)[agg_column].count()
        elif agg_function.lower() == 'min':
            result = df_temp.groupby(group_column)[agg_column].min()
        elif agg_function.lower() == 'max':
            result = df_temp.groupby(group_column)[agg_column].max()
        else:
            return f"Greška: Nepodržana agregaciona funkcija '{agg_function}'"
        
        return f"GROUP BY {group_column}, {agg_function.upper()}({agg_column}):\n{result.to_string()}"
    except Exception as e:
        return f"Greška pri GROUP BY: {e}"

# --- TABLE GENERATION FUNCTIONS ---
def generate_table_from_description(description):
    """Generiše SQL CREATE TABLE naredbu na osnovu opisa."""
    try:
        # Koristi LLM da generiše SQL na osnovu opisa
        prompt = f"""
        Generiši SQL CREATE TABLE naredbu na osnovu sledećeg opisa:
        
        Opis: {description}
        
        Pravila:
        1. Koristi PostgreSQL sintaksu
        2. Dodaj PRIMARY KEY kolonu 'id' kao SERIAL
        3. Koristi odgovarajuće tipove podataka (VARCHAR, INTEGER, DECIMAL, DATE, TEXT, BOOLEAN)
        4. Dodaj NOT NULL ograničenja gde je potrebno
        5. Koristi snake_case za nazive kolona
        6. Dodaj komentare za tabelu i kolone
        
        Vrati samo SQL kod bez dodatnih objašnjenja.
        """
        
        completion = openai.ChatCompletion.create(
            model="deepseek/deepseek-r1:free",
            messages=[{"role": "user", "content": prompt}]
        )
        
        sql_code = completion.choices[0].message.content.strip()
        
        # Očisti SQL kod
        if sql_code.startswith("```sql"):
            sql_code = sql_code[6:]
        if sql_code.endswith("```"):
            sql_code = sql_code[:-3]
        sql_code = sql_code.strip()
        
        return f"Generisana SQL naredba:\n{sql_code}"
        
    except Exception as e:
        return f"Greška pri generisanju tabele: {e}"

def create_table_from_sql(sql_code):
    """Kreira tabelu u bazi na osnovu SQL koda."""
    try:
        engine = get_engine()
        if not engine:
            return "Greška: Nema konekcije sa bazom podataka!"
        
        with engine.connect() as connection:
            connection.execute(sqlalchemy.text(sql_code))
            connection.commit()
        
        return f"Tabela uspešno kreirana u bazi podataka!"
        
    except Exception as e:
        return f"Greška pri kreiranju tabele: {e}"

def generate_sample_data(table_name, num_rows=10):
    """Generiše test podatke za tabelu."""
    try:
        engine = get_engine()
        if not engine:
            return "Greška: Nema konekcije sa bazom podataka!"
        
        # Dohvati strukturu tabele
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        
        table = metadata.tables[table_name]
        columns = [col for col in table.columns if col.name != 'id']
        
        # Generiši INSERT naredbe
        insert_statements = []
        for i in range(num_rows):
            values = []
            for col in columns:
                if 'varchar' in str(col.type).lower():
                    values.append(f"'Test {col.name} {i+1}'")
                elif 'integer' in str(col.type).lower():
                    values.append(str(i+1))
                elif 'decimal' in str(col.type).lower():
                    values.append(str(float(i+1) * 10.5))
                elif 'date' in str(col.type).lower():
                    values.append(f"'2024-01-{i+1:02d}'")
                elif 'boolean' in str(col.type).lower():
                    values.append('true' if i % 2 == 0 else 'false')
                else:
                    values.append("'test'")
            
            insert_sql = f"INSERT INTO {table_name} ({', '.join([col.name for col in columns])}) VALUES ({', '.join(values)});"
            insert_statements.append(insert_sql)
        
        # Izvrši INSERT naredbe
        with engine.connect() as connection:
            for insert_sql in insert_statements:
                connection.execute(sqlalchemy.text(insert_sql))
            connection.commit()
        
        return f"Uspešno generisano {num_rows} test redova za tabelu '{table_name}'"
        
    except Exception as e:
        return f"Greška pri generisanju test podataka: {e}"

def analyze_table_structure(table_name):
    """Analizira strukturu tabele i predlaže poboljšanja."""
    try:
        engine = get_engine()
        if not engine:
            return "Greška: Nema konekcije sa bazom podataka!"
        
        metadata = MetaData()
        metadata.reflect(bind=engine)
        if table_name not in metadata.tables:
            return f"Tabela '{table_name}' ne postoji!"
        
        table = metadata.tables[table_name]
        
        analysis = f"Analiza tabele '{table_name}':\n"
        analysis += f"Broj kolona: {len(table.columns)}\n"
        analysis += f"Broj redova: "
        
        # Dohvati broj redova
        session = get_session()
        if session:
            row_count = session.execute(table.select()).rowcount
            analysis += f"{row_count}\n"
            session.close()
        else:
            analysis += "N/A\n"
        
        analysis += "\nKolone:\n"
        for col in table.columns:
            analysis += f"- {col.name}: {col.type}\n"
            if col.nullable is False:
                analysis += "  (NOT NULL)\n"
            if col.primary_key:
                analysis += "  (PRIMARY KEY)\n"
        
        # Predlozi poboljšanja
        analysis += "\nPredlozi poboljšanja:\n"
        
        # Proveri da li postoje indeksi
        indexes = [idx for idx in table.indexes]
        if not indexes:
            analysis += "- Razmotri dodavanje indeksa za često korišćene kolone\n"
        
        # Proveri tipove podataka
        for col in table.columns:
            if 'varchar' in str(col.type).lower() and '255' in str(col.type):
                analysis += f"- Razmotri optimizaciju dužine VARCHAR za kolonu '{col.name}'\n"
        
        return analysis
        
    except Exception as e:
        return f"Greška pri analizi tabele: {e}"

# --- WRAPPER FUNCTIONS FOR NEW TOOLS ---
def excel_min_wrapper(input_text):
    """Wrapper za MIN funkciju."""
    fields, error = parse_input(input_text, ["column"])
    if error:
        return error
    # Dohvati trenutne podatke iz baze
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_min(data, fields["column"])

def excel_max_wrapper(input_text):
    """Wrapper za MAX funkciju."""
    fields, error = parse_input(input_text, ["column"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_max(data, fields["column"])

def excel_avg_wrapper(input_text):
    """Wrapper za AVG funkciju."""
    fields, error = parse_input(input_text, ["column"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_avg(data, fields["column"])

def excel_count_wrapper(input_text):
    """Wrapper za COUNT funkciju."""
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    if "column:" in input_text:
        fields, error = parse_input(input_text, ["column"])
        if error:
            return error
        return excel_count(data, fields["column"])
    else:
        return excel_count(data)

def excel_sum_wrapper(input_text):
    """Wrapper za SUM funkciju."""
    fields, error = parse_input(input_text, ["column"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_sum(data, fields["column"])

def excel_power_wrapper(input_text):
    """Wrapper za POWER funkciju."""
    fields, error = parse_input(input_text, ["column", "exponent"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_power(data, fields["column"], fields["exponent"])

def excel_sqrt_wrapper(input_text):
    """Wrapper za SQRT funkciju."""
    fields, error = parse_input(input_text, ["column"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_sqrt(data, fields["column"])

def excel_round_wrapper(input_text):
    """Wrapper za ROUND funkciju."""
    fields, error = parse_input(input_text, ["column"])
    if error:
        return error
    decimals = 0
    if "decimals:" in input_text:
        try:
            decimals = int(re.search(r'decimals:\s*(\d+)', input_text).group(1))
        except:
            pass
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_round(data, fields["column"], decimals)

def excel_concatenate_wrapper(input_text):
    """Wrapper za CONCATENATE funkciju."""
    fields, error = parse_input(input_text, ["columns"])
    if error:
        return error
    columns = [col.strip() for col in fields["columns"].split(",")]
    separator = " "
    if "separator:" in input_text:
        try:
            separator = re.search(r'separator:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_concatenate(data, columns, separator)

def excel_if_condition_wrapper(input_text):
    """Wrapper za IF funkciju."""
    fields, error = parse_input(input_text, ["condition_column", "condition_value", "true_value", "false_value"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_if_condition(data, fields["condition_column"], fields["condition_value"], fields["true_value"], fields["false_value"])

def excel_vlookup_wrapper(input_text):
    """Wrapper za VLOOKUP funkciju."""
    fields, error = parse_input(input_text, ["lookup_column", "lookup_value", "return_column"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_vlookup(data, fields["lookup_column"], fields["lookup_value"], fields["return_column"])

def excel_group_by_wrapper(input_text):
    """Wrapper za GROUP BY funkciju."""
    fields, error = parse_input(input_text, ["group_column", "agg_column", "agg_function"])
    if error:
        return error
    table_name = "prodaja_zapis"  # Default tabela
    if "table_name:" in input_text:
        try:
            table_name = re.search(r'table_name:\s*["\']?([^"\',]+)["\']?', input_text).group(1)
        except:
            pass
    data, error = get_table_data_for_charts(table_name, limit=100)
    if error:
        return error
    return excel_group_by(data, fields["group_column"], fields["agg_column"], fields["agg_function"])

def generate_table_from_description_wrapper(input_text):
    """Wrapper za generisanje tabele iz opisa."""
    fields, error = parse_input(input_text, ["description"])
    if error:
        return error
    return generate_table_from_description(fields["description"])

def create_table_from_sql_wrapper(input_text):
    """Wrapper za kreiranje tabele iz SQL koda."""
    fields, error = parse_input(input_text, ["sql_code"])
    if error:
        return error
    return create_table_from_sql(fields["sql_code"])

def generate_sample_data_wrapper(input_text):
    """Wrapper za generisanje test podataka."""
    fields, error = parse_input(input_text, ["table_name"])
    if error:
        return error
    num_rows = 10
    if "num_rows:" in input_text:
        try:
            num_rows = int(re.search(r'num_rows:\s*(\d+)', input_text).group(1))
        except:
            pass
    return generate_sample_data(fields["table_name"], num_rows)

def analyze_table_structure_wrapper(input_text):
    """Wrapper za analizu strukture tabele."""
    fields, error = parse_input(input_text, ["table_name"])
    if error:
        return error
    return analyze_table_structure(fields["table_name"])

# --- ALATI ---
tools = [
    LC_Tool(
        name="Dodaj komitenta",
        func=add_komitent_wrapper,
        description=""
    ),
    LC_Tool(
        name="Dodaj magacin",
        func=add_magacin_wrapper,
        description=""
    ),
    LC_Tool(
        name="Dodaj robu",
        func=add_roba_wrapper,
        description=""
    ),
    LC_Tool(
        name="Prikaži sve magacine",
        func=list_magacini,
        description=""
    ),
    LC_Tool(
        name="Prikaži sve robe",
        func=list_roba,
        description=""
    ),
    LC_Tool(
        name="Prikaži sve komitente",
        func=list_komitenti,
        description=""
    ),
    LC_Tool(
        name="Izveštaj: kupovine za komitenta po PIB i datumu",
        func=get_kupovine_wrapper,
        description=""
    ),
    LC_Tool(
        name="Sačuvaj u fajl",
        func=save_to_file_wrapper,
        description=""
    ),
    LC_Tool(
        name="Učitaj iz fajla",
        func=read_from_file_wrapper,
        description=""
    ),
    LC_Tool(
        name="Dodaj dokument",
        func=add_document_wrapper,
        description=""
    ),
    LC_Tool(
        name="Prikaži dokumente",
        func=get_documents_wrapper,
        description=""
    ),
    LC_Tool(
        name="Sačuvaj snapshot baze",
        func=save_db_snapshot_wrapper,
        description=""
    ),
    LC_Tool(
        name="Lista snapshot-ova",
        func=list_db_snapshots_wrapper,
        description=""
    ),
    LC_Tool(
        name="Informacije o tabeli",
        func=get_table_info_wrapper,
        description=""
    ),
    LC_Tool(
        name="Lista svih tabela",
        func=list_all_tables_wrapper,
        description=""
    ),
    LC_Tool(
        name="Upit tabele",
        func=query_dynamic_table_wrapper,
        description=""
    ),
    LC_Tool(
        name="Kreiraj tabelu magacioneri",
        func=create_magacioneri_table_wrapper,
        description=""
    ),
    LC_Tool(
        name="Dohvati podatke za grafikone",
        func=get_table_data_for_charts,
        description="Dohvata podatke iz tabele za kreiranje grafika. Parametri: table_name (naziv tabele), limit (broj redova, opciono)"
    ),
    LC_Tool(
        name="Kreiraj pie chart",
        func=create_pie_chart,
        description="Kreira pie chart. Parametri: data (DataFrame), x_column (kolona za labele), y_column (kolona za vrednosti, opciono), title (naslov, opciono)"
    ),
    LC_Tool(
        name="Kreiraj bar chart",
        func=create_bar_chart,
        description="Kreira bar chart. Parametri: data (DataFrame), x_column (x osa), y_column (y osa, opciono), title (naslov, opciono)"
    ),
    LC_Tool(
        name="Kreiraj histogram",
        func=create_histogram,
        description="Kreira histogram. Parametri: data (DataFrame), column (kolona), bins (broj binova, opciono), title (naslov, opciono)"
    ),
    LC_Tool(
        name="Kreiraj scatter plot",
        func=create_scatter_plot,
        description="Kreira scatter plot. Parametri: data (DataFrame), x_column (x osa), y_column (y osa), title (naslov, opciono)"
    ),
    LC_Tool(
        name="Kreiraj line chart",
        func=create_line_chart,
        description="Kreira line chart. Parametri: data (DataFrame), x_column (x osa), y_column (y osa), title (naslov, opciono)"
    ),
    LC_Tool(
        name="Generiši PDF sa grafikonom",
        func=generate_chart_pdf,
        description="Generiše PDF sa grafikonom i pratećom tabelom. Parametri: fig (matplotlib figure), table_data (DataFrame), table_name, chart_type, x_column, y_column, title"
    ),
    # --- NOVI ALATI ZA EXCEL FUNKCIJE ---
    LC_Tool(
        name="Excel MIN",
        func=excel_min_wrapper,
        description="Vraća minimalnu vrednost iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel MAX",
        func=excel_max_wrapper,
        description="Vraća maksimalnu vrednost iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel AVG",
        func=excel_avg_wrapper,
        description="Vraća prosečnu vrednost iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel COUNT",
        func=excel_count_wrapper,
        description="Vraća broj redova ili broj ne-null vrednosti u koloni. Parametri: column (naziv kolone, opciono)"
    ),
    LC_Tool(
        name="Excel SUM",
        func=excel_sum_wrapper,
        description="Vraća sumu vrednosti iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel POWER",
        func=excel_power_wrapper,
        description="Računa stepen vrednosti iz kolone. Parametri: column (naziv kolone), exponent (stepen)"
    ),
    LC_Tool(
        name="Excel SQRT",
        func=excel_sqrt_wrapper,
        description="Računa kvadratni koren vrednosti iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel ROUND",
        func=excel_round_wrapper,
        description="Zaokružuje vrednosti iz kolone. Parametri: column (naziv kolone), decimals (broj decimala, opciono)"
    ),
    LC_Tool(
        name="Excel CONCATENATE",
        func=excel_concatenate_wrapper,
        description="Spaja vrednosti iz više kolona. Parametri: columns (lista kolona odvojena zarezom), separator (separator, opciono)"
    ),
    LC_Tool(
        name="Excel IF",
        func=excel_if_condition_wrapper,
        description="Primenjuje IF uslov na kolonu. Parametri: condition_column (kolona za uslov), condition_value (vrednost za poređenje), true_value (vrednost ako je uslov tačan), false_value (vrednost ako je uslov netačan)"
    ),
    LC_Tool(
        name="Excel VLOOKUP",
        func=excel_vlookup_wrapper,
        description="Simulira VLOOKUP funkciju. Parametri: lookup_column (kolona za pretragu), lookup_value (vrednost za pretragu), return_column (kolona za vraćanje)"
    ),
    LC_Tool(
        name="Excel GROUP BY",
        func=excel_group_by_wrapper,
        description="Grupiše podatke i primenjuje agregaciju. Parametri: group_column (kolona za grupisanje), agg_column (kolona za agregaciju), agg_function (funkcija: sum, avg, count, min, max)"
    ),
    # --- NOVI ALATI ZA GENERISANJE TABELA ---
    LC_Tool(
        name="Generiši tabelu iz opisa",
        func=generate_table_from_description_wrapper,
        description="Generiše SQL CREATE TABLE naredbu na osnovu opisa. Parametri: description (opis tabele)"
    ),
    LC_Tool(
        name="Kreiraj tabelu iz SQL",
        func=create_table_from_sql_wrapper,
        description="Kreira tabelu u bazi na osnovu SQL koda. Parametri: sql_code (SQL CREATE TABLE naredba)"
    ),
    LC_Tool(
        name="Generiši test podatke",
        func=generate_sample_data_wrapper,
        description="Generiše test podatke za tabelu. Parametri: table_name (naziv tabele), num_rows (broj redova, opciono)"
    ),
    LC_Tool(
        name="Analiziraj strukturu tabele",
        func=analyze_table_structure_wrapper,
        description="Analizira strukturu tabele i predlaže poboljšanja. Parametri: table_name (naziv tabele)"
    ),
    # --- NOVI ALATI ZA EXCEL FUNKCIJE ---
    LC_Tool(
        name="Excel MIN",
        func=excel_min_wrapper,
        description="Vraća minimalnu vrednost iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel MAX",
        func=excel_max_wrapper,
        description="Vraća maksimalnu vrednost iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel AVG",
        func=excel_avg_wrapper,
        description="Vraća prosečnu vrednost iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel COUNT",
        func=excel_count_wrapper,
        description="Vraća broj redova ili broj ne-null vrednosti u koloni. Parametri: column (naziv kolone, opciono)"
    ),
    LC_Tool(
        name="Excel SUM",
        func=excel_sum_wrapper,
        description="Vraća sumu vrednosti iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel POWER",
        func=excel_power_wrapper,
        description="Računa stepen vrednosti iz kolone. Parametri: column (naziv kolone), exponent (stepen)"
    ),
    LC_Tool(
        name="Excel SQRT",
        func=excel_sqrt_wrapper,
        description="Računa kvadratni koren vrednosti iz kolone. Parametri: column (naziv kolone)"
    ),
    LC_Tool(
        name="Excel ROUND",
        func=excel_round_wrapper,
        description="Zaokružuje vrednosti iz kolone. Parametri: column (naziv kolone), decimals (broj decimala, opciono)"
    ),
    LC_Tool(
        name="Excel CONCATENATE",
        func=excel_concatenate_wrapper,
        description="Spaja vrednosti iz više kolona. Parametri: columns (lista kolona odvojena zarezom), separator (separator, opciono)"
    ),
    LC_Tool(
        name="Excel IF",
        func=excel_if_condition_wrapper,
        description="Primenjuje IF uslov na kolonu. Parametri: condition_column (kolona za uslov), condition_value (vrednost za poređenje), true_value (vrednost ako je uslov tačan), false_value (vrednost ako je uslov netačan)"
    ),
    LC_Tool(
        name="Excel VLOOKUP",
        func=excel_vlookup_wrapper,
        description="Simulira VLOOKUP funkciju. Parametri: lookup_column (kolona za pretragu), lookup_value (vrednost za pretragu), return_column (kolona za vraćanje)"
    ),
    LC_Tool(
        name="Excel GROUP BY",
        func=excel_group_by_wrapper,
        description="Grupiše podatke i primenjuje agregaciju. Parametri: group_column (kolona za grupisanje), agg_column (kolona za agregaciju), agg_function (funkcija: sum, avg, count, min, max)"
    ),
]

try:
    agent = initialize_agent(
        tools, 
        llm, 
        agent="zero-shot-react-description", 
        verbose=False, 
        handle_parsing_errors=True,
        max_iterations=10,  # Ograniči broj iteracija
        early_stopping_method="generate"  # Zaustavi ako agent ne može da reši zadatak
    )
    print("Agent uspešno inicijalizovan")
except Exception as e:
    print(f"Greška pri inicijalizaciji agenta: {e}")
    # Fallback agent configuration
    agent = initialize_agent(
        tools, 
        llm, 
        agent="zero-shot-react-description", 
        verbose=False, 
        handle_parsing_errors=True
    )

# --- LOGIN/REGISTER SISTEM ---
def load_users():
    """Učitava korisnike iz fajla."""
    try:
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}
    except Exception as e:
        print(f"Greška pri učitavanju korisnika: {e}")
        return {}

def save_users(users):
    """Čuva korisnike u fajl."""
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Greška pri čuvanju korisnika: {e}")

def register_user(username, password):
    """Registruje novog korisnika sa hash-ovanom lozinkom."""
    users = load_users()
    if username in users:
        return False, "Korisnik već postoji!"
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    users[username] = {
        "password": hashed_password,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    save_users(users)
    return True, "Korisnik uspešno registrovan!"

def login_user(username, password):
    """Prijavljuje korisnika."""
    users = load_users()
    if username in users:
        if bcrypt.checkpw(password.encode('utf-8'), users[username]["password"].encode('utf-8')):
            return True, "Uspešna prijava!"
        return False, "Pogrešna lozinka!"
    return False, "Korisnik ne postoji!"

# --- LOGIN GUI ---
def show_login_dialog():
    """Prikazuje login dijalog."""
    global login_window
    login_window = tk.Tk()
    login_window.title("Prijava - LLM Aplikacija")
    login_window.geometry("400x300")
    login_window.configure(bg="#222831")
    login_window.resizable(False, False)
    
    x = (login_window.winfo_screenwidth() // 2) - (400 // 2)
    y = (login_window.winfo_screenheight() // 2) - (300 // 2)
    login_window.geometry(f"400x300+{x}+{y}")
    
    tk.Label(login_window, text="🔐 PRIJAVA", bg="#222831", fg="#FFD369", font=("Segoe UI", 16, "bold")).pack(pady=20)
    form_frame = tk.Frame(login_window, bg="#222831")
    form_frame.pack(pady=20)
    
    tk.Label(form_frame, text="Korisničko ime:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(pady=5)
    username_entry = tk.Entry(form_frame, font=("Segoe UI", 12), bg="#393E46", fg="#EEEEEE", width=25)
    username_entry.pack(pady=5)
    
    tk.Label(form_frame, text="Lozinka:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(pady=5)
    password_entry = tk.Entry(form_frame, font=("Segoe UI", 12), bg="#393E46", fg="#EEEEEE", show="*", width=25)
    password_entry.pack(pady=5)
    
    def do_login():
        username = username_entry.get().strip()
        password = password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Greška", "Unesi korisničko ime i lozinku!")
            return
        success, message = login_user(username, password)
        if success:
            global current_user_id
            current_user_id = username
            messagebox.showinfo("Uspeh", f"Prijavljen kao: {username}")
            login_window.destroy()
            start_main_application()
        else:
            messagebox.showerror("Greška", message)
    
    def do_register():
        username = username_entry.get().strip()
        password = password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Greška", "Unesi korisničko ime i lozinku!")
            return
        success, message = register_user(username, password)
        if success:
            messagebox.showinfo("Uspeh", message)
        else:
            messagebox.showerror("Greška", message)
    
    button_frame = tk.Frame(login_window, bg="#222831")
    button_frame.pack(pady=20)
    
    login_btn = tk.Button(button_frame, text="Prijavi se", command=do_login, bg="#00ADB5", fg="#222831", font=("Segoe UI", 12, "bold"), bd=0, padx=20, pady=8)
    login_btn.pack(side=tk.LEFT, padx=10)
    
    register_btn = tk.Button(button_frame, text="Registruj se", command=do_register, bg="#FFD369", fg="#222831", font=("Segoe UI", 12, "bold"), bd=0, padx=20, pady=8)
    register_btn.pack(side=tk.LEFT, padx=10)
    
    login_window.bind("<Return>", lambda e: do_login())
    username_entry.focus()
    login_window.mainloop()

def logout():
    """Odjavljuje korisnika."""
    global current_user_id
    current_user_id = "default"
    if root:
        root.destroy()
    show_login_dialog()

# --- GLAVNA APLIKACIJA ---
def start_main_application():
    """Pokreće glavnu aplikaciju."""
    global root
    create_tables()
    
    root = tk.Tk()
    root.title("LLM Aplikacija")
    root.geometry("1200x800")
    root.configure(bg="#222831")
    
    x = (root.winfo_screenwidth() // 2) - (1200 // 2)
    y = (root.winfo_screenheight() // 2) - (800 // 2)
    root.geometry(f"1200x800+{x}+{y}")
    
    tk.Label(root, text=f"👤 Korisnik: {current_user_id}", bg="#222831", fg="#00ADB5", font=("Segoe UI", 10, "bold")).pack(side=tk.TOP, pady=2)
    tk.Button(root, text="Odjavi se", command=logout, bg="#FF6B6B", fg="#222831", font=("Segoe UI", 10, "bold"), bd=0, padx=10, pady=5).pack(side=tk.TOP, pady=2)
    
    notebook = ttk.Notebook(root)
    notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # --- TAB 1: LLM ćaskanje ---
    frame_chat = tk.Frame(notebook, bg="#222831")
    notebook.add(frame_chat, text="LLM ćaskanje")
    
    chat_text = scrolledtext.ScrolledText(frame_chat, height=25, width=80, state='disabled', bg="#393E46", fg="#EEEEEE", font=("Segoe UI", 12), wrap=tk.WORD, bd=0, padx=10, pady=10)
    chat_text.tag_config("user", foreground="#00ADB5", font=("Segoe UI", 12, "bold"))
    chat_text.tag_config("llm", foreground="#FFD369", font=("Segoe UI", 12))
    chat_text.pack(padx=10, pady=(10,5), fill=tk.BOTH, expand=True)
    
    frame_bottom = tk.Frame(frame_chat, bg="#222831")
    frame_bottom.pack(fill=tk.X, padx=10, pady=5)
    
    text_entry = tk.Entry(frame_bottom, font=("Segoe UI", 12), bg="#393E46", fg="#EEEEEE", insertbackground="#EEEEEE", width=50, bd=0)
    text_entry.pack(side=tk.LEFT, padx=(0,10), pady=5, ipady=6, expand=True, fill=tk.X)
    
    def add_message(role, text):
        chat_text.config(state='normal')
        chat_text.insert(tk.END, f"🧑‍💻 Ти: {text}\n", "user" if role=="user" else "llm")
        chat_text.config(state='disabled')
        chat_text.see(tk.END)
        save_chat_message(current_user_id, role, text)
    
    def send_to_llm(message):
        add_message("user", message)
        status_label.config(text="LLM razmišlja...")
        def llm_thread():
            try:
                completion = openai.ChatCompletion.create(
                    model="deepseek/deepseek-r1:free",
                    messages=[{"role": "user", "content": message}]
                )
                answer = completion.choices[0].message.content
                add_message("llm", answer)
                status_label.config(text="Gotovo.")
            except Exception as e:
                add_message("llm", f"Greška: {e}")
                status_label.config(text="Greška pri LLM komunikaciji.")
        threading.Thread(target=llm_thread, daemon=True).start()
    
    def on_send_text(event=None):
        message = text_entry.get().strip()
        if message:
            text_entry.delete(0, tk.END)
            send_to_llm(message)
    
    text_entry.bind("<Return>", on_send_text)
    
    send_btn = tk.Button(frame_bottom, text="Pošalji", command=on_send_text, bg="#00ADB5", fg="#222831", font=("Segoe UI", 12, "bold"), bd=0, padx=15, pady=5)
    send_btn.pack(side=tk.LEFT, padx=(0,10))
    
    status_label = tk.Label(frame_chat, text="Unesi poruku.", bg="#222831", fg="#FFD369", font=("Segoe UI", 12))
    status_label.pack(pady=(0,10))
    
    # --- TAB 2: LangChain agent ---
    frame_agent = tk.Frame(notebook, bg="#222831")
    notebook.add(frame_agent, text="LangChain agent")
    
    tk.Label(frame_agent, text="Pitaj agenta:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(pady=(10,0))
    agent_entry = tk.Entry(frame_agent, font=("Segoe UI", 12), bg="#393E46", fg="#EEEEEE", width=60)
    agent_entry.pack(pady=5)
    agent_output = scrolledtext.ScrolledText(frame_agent, height=15, width=80, state='normal', bg="#393E46", fg="#EEEEEE", font=("Segoe UI", 12), wrap=tk.WORD, bd=0, padx=10, pady=10)
    agent_output.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
    
    def on_ask_agent():
        query = agent_entry.get().strip()
        if not query:
            messagebox.showwarning("Greška", "Unesi upit!")
            return
        agent_entry.delete(0, tk.END)
        agent_output.insert(tk.END, f"🧑‍💻 Ти: {query}\n")
        agent_output.see(tk.END)
        
        def agent_thread():
            try:
                answer = agent.invoke({"input": query})["output"]
                answer_text = str(answer)
                ui_queue.put(lambda: agent_output.insert(tk.END, f"🤖 Agent: {answer_text}\n") or agent_output.see(tk.END))
            except Exception as e:
                error_msg = str(e)
                ui_queue.put(lambda: agent_output.insert(tk.END, f"Greška: {error_msg}\n") or agent_output.see(tk.END))
        
        threading.Thread(target=agent_thread, daemon=True).start()
    
    tk.Button(frame_agent, text="Pitaj agenta", command=on_ask_agent, bg="#00ADB5", fg="#222831", font=("Segoe UI", 12, "bold"), bd=0, padx=15, pady=5).pack(pady=5)
    
    # --- TAB 3: Baza podataka ---
    frame_database = tk.Frame(notebook, bg="#222831")
    notebook.add(frame_database, text="Baza podataka")
    
    top_frame = tk.Frame(frame_database, bg="#222831")
    top_frame.pack(fill=tk.X, padx=10, pady=10)
    
    tk.Label(top_frame, text="Izaberi tabelu:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(0,10))
    table_var = tk.StringVar()
    table_combo = ttk.Combobox(top_frame, textvariable=table_var, font=("Segoe UI", 12), width=20)
    table_combo.pack(side=tk.LEFT, padx=(0,10))
    
    db_status_label = tk.Label(frame_database, text="Proveravam bazu podataka...", bg="#222831", fg="#FFD369", font=("Segoe UI", 10))
    db_status_label.pack(pady=(0,10))
    
    def check_db_connection():
        engine = get_engine()
        db_status_label.config(text="Prijavljen na bazu podataka" if engine else "Baza podataka nije dostupna", fg="#00ADB5" if engine else "#FF6B6B")
    
    root.after(1000, check_db_connection)
    root.after(1500, create_tables)
    
    current_table_data = []
    current_columns = []
    
    def refresh_tables():
        """Osvežava listu tabela."""
        engine = get_engine()
        if not engine:
            messagebox.showwarning("Upozorenje", "Baza podataka nije dostupna")
            table_combo['values'] = []
            return
        try:
            metadata = MetaData()
            metadata.reflect(bind=engine)
            tables = list(metadata.tables.keys())
            table_combo['values'] = tables
            if tables:
                table_combo.set(tables[0])
                table_var.set(tables[0])
        except Exception as e:
            messagebox.showerror("Greška", f"Greška pri učitavanju tabela: {e}")
    
    def view_table_data():
        """Prikazuje podatke iz tabele."""
        table_name = table_var.get()
        if not table_name:
            messagebox.showwarning("Upozorenje", "Izaberi tabelu!")
            return
        try:
            for item in tree.get_children():
                tree.delete(item)
            engine = get_engine()
            if not engine:
                messagebox.showwarning("Upozorenje", "Baza podataka nije dostupna")
                return
            metadata = MetaData()
            metadata.reflect(bind=engine)
            if table_name not in metadata.tables:
                messagebox.showerror("Greška", f"Tabela '{table_name}' ne postoji!")
                return
            table = metadata.tables[table_name]
            session = get_session()
            if not session:
                messagebox.showwarning("Upozorenje", "Baza podataka nije dostupna")
                return
            result = session.execute(table.select().limit(100)).fetchall()
            session.close()
            columns = [col.name for col in table.columns]
            current_columns.clear()
            current_columns.extend(columns)
            tree['columns'] = columns
            tree['show'] = 'headings'
            for col in columns:
                tree.heading(col, text=col)
                tree.column(col, width=100, minwidth=50)
            current_table_data.clear()
            for row in result:
                row_data = list(row)
                current_table_data.append(row_data)
                tree.insert('', 'end', values=row_data)
            db_status_label.config(text=f"Prikazano {len(result)} redova iz tabele '{table_name}'")
        except Exception as e:
            error_msg = str(e)
            ui_queue.put(lambda: messagebox.showerror("Greška", f"Greška pri prikazivanju podataka: {error_msg}") or db_status_label.config(text="Greška pri učitavanju podataka"))
    
    def edit_selected_record():
        """Uređuje izabrani red."""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Upozorenje", "Izaberi red za uređivanje!")
            return
        item = selected[0]
        values = tree.item(item, 'values')
        if not current_columns:
            messagebox.showerror("Greška", "Nema podataka o kolonama!")
            return
        edit_window = tk.Toplevel(root)
        edit_window.title("Uredi red")
        edit_window.geometry("400x300")
        edit_window.configure(bg="#222831")
        entries = {}
        for i, col in enumerate(current_columns):
            tk.Label(edit_window, text=f"{col}:", bg="#222831", fg="#FFD369").pack(pady=2)
            entry = tk.Entry(edit_window, bg="#393E46", fg="#EEEEEE")
            entry.insert(0, values[i] if i < len(values) else "")
            entry.pack(pady=2)
            entries[col] = entry
        
        def save_changes():
            try:
                new_values = {col: entry.get() for col, entry in entries.items()}
                record_id = values[0]
                success_count = 0
                total_updates = 0
                for col, new_value in new_values.items():
                    if col.lower() != 'id':
                        total_updates += 1
                        result = update_table_record(table_var.get(), record_id, col, new_value)
                        if "uspešno" in result.lower():
                            success_count += 1
                if success_count == total_updates:
                    show_success_message("Uspeh", f"Uspešno ažurirano {success_count} polja!")
                    edit_window.destroy()
                    view_table_data()
                else:
                    show_info_message("Informacija", f"Ažurirano {success_count} od {total_updates} polja.")
            except Exception as e:
                messagebox.showerror("Greška", f"Greška pri čuvanju: {e}")
        
        tk.Button(edit_window, text="Sačuvaj", command=save_changes, bg="#00ADB5", fg="#222831", font=("Segoe UI", 12, "bold")).pack(pady=10)
    
    def delete_selected_record():
        """Briše izabrani red."""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Upozorenje", "Izaberi red za brisanje!")
            return
        if not messagebox.askyesno("Potvrda", "Da li ste sigurni da želite da obrišete ovaj red?"):
            return
        item = selected[0]
        values = tree.item(item, 'values')
        try:
            record_id = values[0]
            result = delete_table_record(table_var.get(), record_id)
            if "uspešno" in result.lower():
                show_success_message("Uspeh", "Red uspešno obrisan!")
                view_table_data()
            else:
                messagebox.showerror("Greška", result)
        except Exception as e:
            messagebox.showerror("Greška", f"Greška pri brisanju: {e}")
    
    def add_new_record():
        """Dodaje novi red."""
        if not current_columns:
            messagebox.showerror("Greška", "Nema podataka o kolonama!")
            return
        add_window = tk.Toplevel(root)
        add_window.title("Dodaj novi red")
        add_window.geometry("400x300")
        add_window.configure(bg="#222831")
        entries = {}
        for col in current_columns:
            if col.lower() != 'id':
                tk.Label(add_window, text=f"{col}:", bg="#222831", fg="#FFD369").pack(pady=2)
                entry = tk.Entry(add_window, bg="#393E46", fg="#EEEEEE")
                entry.pack(pady=2)
                entries[col] = entry
        
        def save_new_record():
            try:
                new_values = {col: entry.get() for col, entry in entries.items()}
                result = insert_table_record(table_var.get(), new_values)
                if "uspešno" in result.lower():
                    messagebox.showinfo("Uspeh", "Novi red uspešno dodat!")
                    add_window.destroy()
                    view_table_data()
                else:
                    messagebox.showerror("Greška", result)
            except Exception as e:
                messagebox.showerror("Greška", f"Greška pri dodavanju: {e}")
        
        tk.Button(add_window, text="Dodaj", command=save_new_record, bg="#00ADB5", fg="#222831", font=("Segoe UI", 12, "bold")).pack(pady=10)
    
    def execute_sql_query():
        """Izvršava SQL upit."""
        query = sql_entry.get("1.0", tk.END).strip()
        if not query:
            messagebox.showwarning("Upozorenje", "Unesi SQL upit!")
            return
        try:
            engine = get_engine()
            if not engine:
                messagebox.showwarning("Upozorenje", "Baza podataka nije dostupna")
                return
            with engine.connect() as connection:
                result = connection.execute(sqlalchemy.text(query))
                columns = result.keys()
                rows = result.fetchall()
                for item in result_tree.get_children():
                    result_tree.delete(item)
                result_tree['columns'] = columns
                result_tree['show'] = 'headings'
                for col in columns:
                    result_tree.heading(col, text=col)
                    result_tree.column(col, width=100, minwidth=50)
                for row in rows:
                    result_tree.insert('', 'end', values=row)
                db_status_label.config(text=f"Izvršen upit: {len(rows)} redova vraćeno")
        except Exception as e:
            error_message = str(e)
            ui_queue.put(lambda: messagebox.showerror("Greška", f"Greška pri izvršavanju upita: {error_message}") or db_status_label.config(text="Greška pri izvršavanju upita"))
    
    buttons_frame = tk.Frame(frame_database, bg="#222831")
    buttons_frame.pack(fill=tk.X, padx=10, pady=5)
    
    tk.Button(buttons_frame, text="Osveži tabele", command=refresh_tables, bg="#00ADB5", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    tk.Button(buttons_frame, text="Prikaži podatke", command=view_table_data, bg="#00ADB5", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    tk.Button(buttons_frame, text="Uredi", command=edit_selected_record, bg="#FFD369", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    tk.Button(buttons_frame, text="Obriši", command=delete_selected_record, bg="#FF6B6B", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    tk.Button(buttons_frame, text="Dodaj novi", command=add_new_record, bg="#4ECDC4", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    
    table_frame = tk.Frame(frame_database, bg="#222831")
    table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    tree = ttk.Treeview(table_frame, show='headings')
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    tree_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=tree.yview)
    tree_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    tree.configure(yscrollcommand=tree_scrollbar.set)
    
    sql_frame = tk.Frame(frame_database, bg="#222831")
    sql_frame.pack(fill=tk.X, padx=10, pady=10)
    
    tk.Label(sql_frame, text="SQL upit:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(anchor=tk.W)
    sql_entry = scrolledtext.ScrolledText(sql_frame, height=3, bg="#393E46", fg="#EEEEEE", font=("Segoe UI", 10))
    sql_entry.pack(fill=tk.X, pady=5)
    
    tk.Button(sql_frame, text="Izvrši upit", command=execute_sql_query, bg="#00ADB5", fg="#222831", font=("Segoe UI", 10, "bold")).pack(pady=5)
    
    results_frame = tk.Frame(frame_database, bg="#222831")
    results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    tk.Label(results_frame, text="Rezultati upita:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(anchor=tk.W)
    result_tree = ttk.Treeview(results_frame, show='headings')
    result_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    result_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=result_tree.yview)
    result_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    result_tree.configure(yscrollcommand=result_scrollbar.set)
    
    # --- TAB 4: Grafikoni ---
    frame_charts = tk.Frame(notebook, bg="#222831")
    notebook.add(frame_charts, text="Grafikoni")
    
    # Top frame za kontrole
    charts_top_frame = tk.Frame(frame_charts, bg="#222831")
    charts_top_frame.pack(fill=tk.X, padx=10, pady=10)
    
    # Kontrole za tabelu
    tk.Label(charts_top_frame, text="Izaberi tabelu:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(0,10))
    charts_table_var = tk.StringVar()
    charts_table_combo = ttk.Combobox(charts_top_frame, textvariable=charts_table_var, font=("Segoe UI", 12), width=20)
    charts_table_combo.pack(side=tk.LEFT, padx=(0,10))
    
    # Kontrole za tip grafikona
    tk.Label(charts_top_frame, text="Tip grafikona:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(20,10))
    chart_type_var = tk.StringVar(value="bar")
    chart_type_combo = ttk.Combobox(charts_top_frame, textvariable=chart_type_var, 
                                   values=["bar", "pie", "histogram", "scatter", "line"], 
                                   font=("Segoe UI", 12), width=15)
    chart_type_combo.pack(side=tk.LEFT, padx=(0,10))
    
    # Kontrole za kolone
    tk.Label(charts_top_frame, text="X kolona:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(20,10))
    x_column_var = tk.StringVar()
    x_column_combo = ttk.Combobox(charts_top_frame, textvariable=x_column_var, font=("Segoe UI", 12), width=15)
    x_column_combo.pack(side=tk.LEFT, padx=(0,10))
    
    tk.Label(charts_top_frame, text="Y kolona:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(20,10))
    y_column_var = tk.StringVar()
    y_column_combo = ttk.Combobox(charts_top_frame, textvariable=y_column_var, font=("Segoe UI", 12), width=15)
    y_column_combo.pack(side=tk.LEFT, padx=(0,10))
    
    # Dugmad za akcije
    charts_buttons_frame = tk.Frame(frame_charts, bg="#222831")
    charts_buttons_frame.pack(fill=tk.X, padx=10, pady=5)
    
    def refresh_charts_tables():
        """Osvežava listu tabela za grafikone."""
        engine = get_engine()
        if not engine:
            messagebox.showwarning("Upozorenje", "Baza podataka nije dostupna")
            charts_table_combo['values'] = []
            return
        try:
            metadata = MetaData()
            metadata.reflect(bind=engine)
            tables = list(metadata.tables.keys())
            charts_table_combo['values'] = tables
            if tables:
                charts_table_combo.set(tables[0])
                charts_table_var.set(tables[0])
        except Exception as e:
            messagebox.showerror("Greška", f"Greška pri učitavanju tabela: {e}")
    
    def update_chart_columns():
        """Ažurira listu kolona kada se izabere tabela."""
        table_name = charts_table_var.get()
        if not table_name:
            return
        try:
            engine = get_engine()
            if not engine:
                return
            metadata = MetaData()
            metadata.reflect(bind=engine)
            if table_name not in metadata.tables:
                return
            table = metadata.tables[table_name]
            columns = [col.name for col in table.columns]
            x_column_combo['values'] = columns
            y_column_combo['values'] = columns
            if columns:
                x_column_combo.set(columns[0])
                y_column_combo.set(columns[1] if len(columns) > 1 else columns[0])
        except Exception as e:
            print(f"Greška pri ažuriranju kolona: {e}")
    
    def create_chart():
        """Kreira grafikon na osnovu izabranih parametara."""
        table_name = charts_table_var.get()
        chart_type = chart_type_var.get()
        x_column = x_column_var.get()
        y_column = y_column_var.get()
        
        if not table_name:
            messagebox.showwarning("Upozorenje", "Izaberi tabelu!")
            return
        
        if not x_column:
            messagebox.showwarning("Upozorenje", "Izaberi X kolonu!")
            return
        
        try:
            # Dohvati podatke
            data, error = get_table_data_for_charts(table_name, limit=100)
            if error:
                messagebox.showerror("Greška", error)
                return
            
            if data.empty:
                messagebox.showwarning("Upozorenje", "Tabela je prazna!")
                return
            
            # Kreiraj grafikon
            fig = None
            if chart_type == "pie":
                fig = create_pie_chart(data, x_column, y_column, f"Pie Chart - {table_name}")
            elif chart_type == "bar":
                fig = create_bar_chart(data, x_column, y_column, f"Bar Chart - {table_name}")
            elif chart_type == "histogram":
                fig = create_histogram(data, x_column, bins=10, title=f"Histogram - {table_name}")
            elif chart_type == "scatter":
                if not y_column:
                    messagebox.showwarning("Upozorenje", "Za scatter plot potrebne su X i Y kolone!")
                    return
                fig = create_scatter_plot(data, x_column, y_column, f"Scatter Plot - {table_name}")
            elif chart_type == "line":
                if not y_column:
                    messagebox.showwarning("Upozorenje", "Za line chart potrebne su X i Y kolone!")
                    return
                fig = create_line_chart(data, x_column, y_column, f"Line Chart - {table_name}")
            
            if fig:
                # Sačuvaj informacije o grafikonu
                global current_chart_fig, current_chart_data, current_chart_info
                current_chart_fig = fig
                current_chart_data = data
                current_chart_info = {
                    'table_name': table_name,
                    'chart_type': chart_type,
                    'x_column': x_column,
                    'y_column': y_column,
                    'title': f"{chart_type.title()} Chart - {table_name}"
                }
                # Prikaži grafikon
                display_chart(fig)
            else:
                messagebox.showerror("Greška", "Greška pri kreiranju grafikona!")
                
        except Exception as e:
            messagebox.showerror("Greška", f"Greška pri kreiranju grafikona: {e}")
    
    def display_chart(fig):
        """Prikazuje grafikon u GUI-u."""
        # Očisti prethodni grafikon iz canvas-a
        chart_canvas.delete("all")
        
        # Kreiraj frame za grafikon i dugmad
        chart_container = tk.Frame(chart_canvas, bg="#222831")
        chart_canvas.create_window(0, 0, anchor=tk.NW, window=chart_container)
        
        # Kreiraj canvas za grafikon
        canvas = FigureCanvasTkAgg(fig, chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Dodaj toolbar za navigaciju
        from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk
        toolbar = NavigationToolbar2Tk(canvas, chart_container)
        toolbar.update()
        
        # Frame za dugmad
        chart_buttons_frame = tk.Frame(chart_container, bg="#222831")
        chart_buttons_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Ažuriraj scroll region nakon što se widget-ovi dodaju
        chart_container.update_idletasks()
        chart_canvas.configure(scrollregion=chart_canvas.bbox("all"))
        
        def download_chart_pdf():
            """Preuzima grafikon kao PDF."""
            global current_chart_fig, current_chart_data, current_chart_info
            if current_chart_fig and current_chart_data and current_chart_info:
                success, message = generate_chart_pdf(
                    current_chart_fig,
                    current_chart_data,
                    current_chart_info['table_name'],
                    current_chart_info['chart_type'],
                    current_chart_info['x_column'],
                    current_chart_info['y_column'],
                    current_chart_info['title']
                )
                if success:
                    messagebox.showinfo("Uspeh", message)
                else:
                    messagebox.showerror("Greška", message)
            else:
                messagebox.showwarning("Upozorenje", "Nema grafikona za preuzimanje!")
        
        def clear_chart():
            """Briše prikazani grafikon."""
            global current_chart_fig, current_chart_data, current_chart_info
            current_chart_fig = None
            current_chart_data = None
            current_chart_info = None
            
            # Očisti canvas
            chart_canvas.delete("all")
            
            # Prikaži poruku
            chart_canvas.create_text(
                chart_canvas.winfo_width()//2, 
                chart_canvas.winfo_height()//2,
                text="Grafikon je obrisan\nKreiraj novi grafikon",
                fill="#FFD369",
                font=("Segoe UI", 12),
                anchor=tk.CENTER
            )
        
        # Dugmad za akcije
        tk.Button(chart_buttons_frame, text="📥 Preuzmi PDF", command=download_chart_pdf,
                  bg="#00ADB5", fg="#222831", font=("Segoe UI", 10, "bold"), bd=0, padx=15, pady=5).pack(side=tk.LEFT, padx=5)
        tk.Button(chart_buttons_frame, text="🗑️ Obriši grafikon", command=clear_chart,
                  bg="#FF6B6B", fg="#222831", font=("Segoe UI", 10, "bold"), bd=0, padx=15, pady=5).pack(side=tk.LEFT, padx=5)
    
    def view_charts_table_data():
        """Prikazuje podatke iz tabele za grafikone."""
        table_name = charts_table_var.get()
        if not table_name:
            messagebox.showwarning("Upozorenje", "Izaberi tabelu!")
            return
        try:
            for item in charts_tree.get_children():
                charts_tree.delete(item)
            
            data, error = get_table_data_for_charts(table_name, limit=50)
            if error:
                messagebox.showerror("Greška", error)
                return
            
            if data.empty:
                messagebox.showwarning("Upozorenje", "Tabela je prazna!")
                return
            
            # Prikaži podatke u treeview
            columns = list(data.columns)
            charts_tree['columns'] = columns
            charts_tree['show'] = 'headings'
            
            # Prilagodi širinu kolona na osnovu sadržaja
            for col in columns:
                charts_tree.heading(col, text=col)
                # Izračunaj optimalnu širinu kolone
                max_width = len(str(col)) * 10  # Minimalna širina za header
                for value in data[col].astype(str).head(20):  # Proveri prvih 20 redova
                    width = len(str(value)) * 8
                    if width > max_width:
                        max_width = width
                # Ograniči maksimalnu širinu
                max_width = min(max_width, 200)
                charts_tree.column(col, width=max_width, minwidth=50)
            
            # Dodaj podatke u chunks da ne blokira GUI
            def add_data_in_chunks():
                chunk_size = 10
                for i in range(0, len(data), chunk_size):
                    chunk = data.iloc[i:i+chunk_size]
                    for index, row in chunk.iterrows():
                        charts_tree.insert('', 'end', values=list(row))
                    # Ažuriraj GUI nakon svakog chunka
                    charts_tree.update_idletasks()
            
            # Pokreni u thread da ne blokira GUI
            threading.Thread(target=add_data_in_chunks, daemon=True).start()
                
        except Exception as e:
            messagebox.showerror("Greška", f"Greška pri prikazivanju podataka: {e}")
    
    tk.Button(charts_buttons_frame, text="Osveži tabele", command=refresh_charts_tables, 
              bg="#00ADB5", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    tk.Button(charts_buttons_frame, text="Prikaži podatke", command=view_charts_table_data, 
              bg="#00ADB5", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    tk.Button(charts_buttons_frame, text="Kreiraj grafikon", command=create_chart, 
              bg="#FFD369", fg="#222831", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
    
    # Frame za prikaz tabele i grafikona - FIKSNE VELIČINE
    charts_content_frame = tk.Frame(frame_charts, bg="#222831")
    charts_content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    # Levi deo - tabela (FIKSNA VELIČINA)
    charts_table_frame = tk.Frame(charts_content_frame, bg="#222831", width=400, height=400)
    charts_table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)
    charts_table_frame.pack_propagate(False)  # Sprečava proširivanje
    
    tk.Label(charts_table_frame, text="Podaci iz tabele:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(anchor=tk.W, pady=(0,5))
    
    # Frame za treeview i scrollbar
    tree_frame = tk.Frame(charts_table_frame, bg="#222831")
    tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    charts_tree = ttk.Treeview(tree_frame, show='headings', height=12)
    charts_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    # Horizontalni scrollbar za široke tabele
    charts_tree_h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=charts_tree.xview)
    charts_tree_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
    
    # Vertikalni scrollbar
    charts_tree_v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=charts_tree.yview)
    charts_tree_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    charts_tree.configure(yscrollcommand=charts_tree_v_scrollbar.set, xscrollcommand=charts_tree_h_scrollbar.set)
    
    # Desni deo - grafikon (FIKSNA VELIČINA)
    chart_display_frame = tk.Frame(charts_content_frame, bg="#222831", width=600, height=400)
    chart_display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False)
    chart_display_frame.pack_propagate(False)  # Sprečava proširivanje
    
    tk.Label(chart_display_frame, text="Grafikon:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(anchor=tk.W, pady=(0,5))
    
    # Frame za grafikon sa skrolbarom
    chart_canvas_frame = tk.Frame(chart_display_frame, bg="#222831")
    chart_canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    # Canvas za grafikon sa skrolbarom
    chart_canvas = tk.Canvas(chart_canvas_frame, bg="#222831", highlightthickness=0)
    chart_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    # Vertikalni skrolbar za grafikon
    chart_v_scrollbar = ttk.Scrollbar(chart_canvas_frame, orient=tk.VERTICAL, command=chart_canvas.yview)
    chart_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # Horizontalni skrolbar za grafikon
    chart_h_scrollbar = ttk.Scrollbar(chart_display_frame, orient=tk.HORIZONTAL, command=chart_canvas.xview)
    chart_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
    
    chart_canvas.configure(yscrollcommand=chart_v_scrollbar.set, xscrollcommand=chart_h_scrollbar.set)
    
    # Chat agent frame ispod
    charts_chat_frame = tk.Frame(frame_charts, bg="#222831")
    charts_chat_frame.pack(fill=tk.X, padx=10, pady=10)
    
    tk.Label(charts_chat_frame, text="Chat sa agentom za grafikone:", bg="#222831", fg="#FFD369", font=("Segoe UI", 12)).pack(pady=(10,0))
    charts_agent_entry = tk.Entry(charts_chat_frame, font=("Segoe UI", 12), bg="#393E46", fg="#EEEEEE", width=60)
    charts_agent_entry.pack(pady=5)
    charts_agent_output = scrolledtext.ScrolledText(charts_chat_frame, height=8, width=80, state='normal', 
                                                   bg="#393E46", fg="#EEEEEE", font=("Segoe UI", 12), wrap=tk.WORD, bd=0, padx=10, pady=10)
    charts_agent_output.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
    
    def on_ask_charts_agent():
        query = charts_agent_entry.get().strip()
        if not query:
            messagebox.showwarning("Greška", "Unesi upit!")
            return
        charts_agent_entry.delete(0, tk.END)
        charts_agent_output.insert(tk.END, f"🧑‍💻 Ти: {query}\n")
        charts_agent_output.see(tk.END)
        
        def charts_agent_thread():
            try:
                answer = agent.invoke({"input": query})["output"]
                answer_text = str(answer)
                ui_queue.put(lambda: charts_agent_output.insert(tk.END, f"🤖 Agent: {answer_text}\n") or charts_agent_output.see(tk.END))
            except Exception as e:
                error_msg = str(e)
                ui_queue.put(lambda: charts_agent_output.insert(tk.END, f"Greška: {error_msg}\n") or charts_agent_output.see(tk.END))
        
        threading.Thread(target=charts_agent_thread, daemon=True).start()
    
    tk.Button(charts_chat_frame, text="Pitaj agenta", command=on_ask_charts_agent, 
              bg="#00ADB5", fg="#222831", font=("Segoe UI", 12, "bold"), bd=0, padx=15, pady=5).pack(pady=5)
    
    # Poveži događaje
    charts_table_combo.bind("<<ComboboxSelected>>", lambda e: update_chart_columns())
    
    # Inicijalno učitavanje
    try:
        root.after(2000, refresh_charts_tables)
    except Exception as e:
        print(f"Greška pri zakazivanju refresh_charts_tables: {e}")
    
    try:
        root.after(100, process_ui_queue)
    except Exception as e:
        print(f"Greška pri zakazivanju process_ui_queue: {e}")
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("Aplikacija prekinuta od strane korisnika")
    except Exception as e:
        print(f"Greška u mainloop: {e}")
    finally:
        print("Aplikacija zatvorena")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--no-login":
        print("Pokretanje bez login-a za testiranje...")
        current_user_id = "test_user"
        start_main_application()
    else:
        show_login_dialog()