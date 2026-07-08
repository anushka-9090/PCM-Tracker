import os, datetime
from flask import Flask, jsonify, request, send_from_directory
from sqlalchemy import create_engine, Column, Integer, String, Date, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# Point DATABASE_URL to your MS SQL Server, e.g.:
# mssql+pyodbc://user:pass@server/dbname?driver=ODBC+Driver+17+for+SQL+Server
# Leave unset to use local SQLite (zero setup).
DB_URL = os.environ.get("DATABASE_URL", "sqlite:///tracker.db")
engine = create_engine(DB_URL)
Session = sessionmaker(bind=engine)
Base = declarative_base()

START = datetime.date(2026, 7, 1)
END = datetime.date(2027, 4, 30)

CHAPTERS = {
    "Physics": ["Chapter 1: Electric Charges and Fields", "Chapter 2: Electrostatic Potential and Capacitance", "Chapter 3: Current Electricity", "Chapter 4: Moving Charges and Magnetism", "Chapter 5: Magnetism and Matter", "Chapter 6: Electromagnetic Induction", "Chapter 7: Alternating Current", "Chapter 8: Electromagnetic Waves", "Chapter 9: Ray Optics and Optical Instruments", "Chapter 10: Wave Optics", "Chapter 11: Dual Nature of Radiation and Matter", "Chapter 12: Atoms", "Chapter 13: Nuclei", "Chapter 14: Semiconductor Electronics: Materials, Devices and Simple Circuits"],
    "Chemistry": ["Unit 1: Solutions", "Unit 2: Electrochemistry", "Unit 3: Chemical Kinetics", "Unit 4: The d-and f-Block Elements", "Unit 5: Coordination Compounds", "Unit 6: Haloalkanes and Haloarenes", "Unit 7: Alcohols, Phenols and Ethers", "Unit 8: Aldehydes, Ketones and Carboxylic Acids", "Unit 9: Amines", "Unit 10: Biomolecules"],
    "Maths": ["Chapter 1: Relations and Functions", "Chapter 2: Inverse Trigonometric Functions", "Chapter 3: Matrices", "Chapter 4: Determinants", "Chapter 5: Continuity and Differentiability", "Chapter 6: Application of Derivatives", "Chapter 7: Integrals", "Chapter 8: Application of Integrals", "Chapter 9: Differential Equations", "Chapter 10: Vector Algebra", "Chapter 11: Three Dimensional Geometry", "Chapter 12: Linear Programming", "Chapter 13: Probability"],
}


class Chapter(Base):
    __tablename__ = "chapters"
    id = Column(Integer, primary_key=True)
    subject = Column(String(20))
    name = Column(String(200))
    position = Column(Integer)


class CalEntry(Base):
    __tablename__ = "cal_entries"
    id = Column(Integer, primary_key=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id"))
    date = Column(Date)
    status = Column(String(1))  # 'P' or 'D' (done)


class ResEntry(Base):
    __tablename__ = "res_entries"
    id = Column(Integer, primary_key=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id"))
    field = Column(String(20))  # ncert / exemplar / o1 / jm
    value = Column(Boolean, default=False)


Base.metadata.create_all(engine)

# seed/sync chapters: add missing ones, drop ones no longer in the list (keeps calendar/resource data for chapters that remain)
with Session() as s:
    existing = {(c.subject, c.name): c for c in s.query(Chapter).all()}
    wanted = set()
    for subj, chaps in CHAPTERS.items():
        for i, c in enumerate(chaps):
            wanted.add((subj, c))
            if (subj, c) not in existing:
                s.add(Chapter(subject=subj, name=c, position=i))
            else:
                existing[(subj, c)].position = i
    for key, ch in existing.items():
        if key not in wanted:
            s.query(CalEntry).filter_by(chapter_id=ch.id).delete()
            s.query(ResEntry).filter_by(chapter_id=ch.id).delete()
            s.delete(ch)
    s.commit()

app = Flask(__name__, static_folder="static")


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/state")
def state():
    with Session() as s:
        chapters = s.query(Chapter).order_by(Chapter.subject, Chapter.position).all()
        cal = s.query(CalEntry).all()
        res = s.query(ResEntry).all()
        subjects = {}
        for c in chapters:
            subjects.setdefault(c.subject, []).append({"id": c.id, "name": c.name})
        calendar = {}
        for e in cal:
            calendar.setdefault(str(e.chapter_id), {})[e.date.isoformat()] = e.status
        resources = {}
        for r in res:
            resources.setdefault(str(r.chapter_id), {})[r.field] = r.value
        return jsonify({
            "subjects": subjects,
            "calendar": calendar,
            "resources": resources,
            "start": START.isoformat(),
            "end": END.isoformat(),
            "today": datetime.date.today().isoformat(),
        })


@app.route("/api/calendar/toggle", methods=["POST"])
def toggle_calendar():
    data = request.json
    chapter_id, date_str = data["chapter_id"], data["date"]
    d = datetime.date.fromisoformat(date_str)
    with Session() as s:
        entry = s.query(CalEntry).filter_by(chapter_id=chapter_id, date=d).first()
        order = [None, "P", "D"]
        cur = entry.status if entry else None
        nxt = order[(order.index(cur) + 1) % len(order)]
        if entry is None and nxt is not None:
            s.add(CalEntry(chapter_id=chapter_id, date=d, status=nxt))
        elif entry is not None:
            if nxt is None:
                s.delete(entry)
            else:
                entry.status = nxt
        s.commit()
        return jsonify({"status": nxt})


@app.route("/api/resource/toggle", methods=["POST"])
def toggle_resource():
    data = request.json
    chapter_id, field = data["chapter_id"], data["field"]
    with Session() as s:
        entry = s.query(ResEntry).filter_by(chapter_id=chapter_id, field=field).first()
        if entry is None:
            entry = ResEntry(chapter_id=chapter_id, field=field, value=True)
            s.add(entry)
            newval = True
        else:
            entry.value = not entry.value
            newval = entry.value
        s.commit()
        return jsonify({"value": newval})


@app.route("/api/today")
def today():
    d = datetime.date.today()
    with Session() as s:
        entries = s.query(CalEntry).filter_by(date=d).all()
        chapters = {c.id: c for c in s.query(Chapter).all()}
        todo = [{"subject": chapters[e.chapter_id].subject,
                  "chapter": chapters[e.chapter_id].name,
                  "status": e.status} for e in entries]
        return jsonify(todo)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
