# -*- coding: utf-8 -*-

import sqlite3
import os

from config import DB_FILE

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), DB_FILE)

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS college_info (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    logourl      TEXT,
    college_name TEXT,
    rankTypeShow TEXT,
    rankType     TEXT,
    rank         TEXT,
    globalRank   TEXT,
    uniqueRank   TEXT,
    province     TEXT,
    city         TEXT,
    location     TEXT,
    school_type  TEXT,
    education    TEXT,
    nature       TEXT,
    batch        TEXT,
    score_city   TEXT,
    score_list   TEXT,
    tag          TEXT,
    logo         BLOB
);

CREATE TABLE IF NOT EXISTS schoolscore (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    legalName     TEXT,
    province      TEXT,
    year          TEXT,
    curriculum    TEXT,
    batchName     TEXT,
    enrollType    TEXT,
    minScore      TEXT,
    minScoreOrder TEXT,
    minCha        TEXT,
    enrollNum     TEXT
);

CREATE TABLE IF NOT EXISTS majorscore (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    legalName             TEXT,
    majorName             TEXT,
    province              TEXT,
    year                  TEXT,
    curriculum            TEXT,
    batchName             TEXT,
    tags                  TEXT,
    minScore              TEXT,
    minScoreOrder         TEXT,
    simpleMajorName       TEXT,
    majorNameDesc         TEXT,
    simplifySpecialCourse TEXT,
    specialCourse         TEXT,
    majorGroup            TEXT
);

CREATE TABLE IF NOT EXISTS college_plan (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    legalName         TEXT,
    major_name        TEXT,
    province          TEXT,
    curriculum        TEXT,
    category          TEXT,
    year              TEXT,
    batch_name        TEXT,
    enroll_num        TEXT,
    tuition           TEXT,
    lengthOfSchooling TEXT,
    selectSubjects    TEXT,
    majorGroup        TEXT
);

CREATE INDEX IF NOT EXISTS idx_college_info_name ON college_info(college_name);
CREATE INDEX IF NOT EXISTS idx_schoolscore_name ON schoolscore(legalName, province, year);
CREATE INDEX IF NOT EXISTS idx_majorscore_name ON majorscore(legalName, province, year);
CREATE INDEX IF NOT EXISTS idx_college_plan_name ON college_plan(legalName, province, year);
"""


class DBConn:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.execute("PRAGMA journal_mode=WAL")

    def init_tables(self):
        cursor = self.conn.cursor()
        cursor.executescript(CREATE_TABLES_SQL)
        self.conn.commit()
        cursor.close()

    def execSql(self, sqlstr, params=None):
        cursor = self.conn.cursor()
        if params:
            cursor.execute(sqlstr, params)
        else:
            cursor.execute(sqlstr)
        self.conn.commit()
        cursor.close()

    def execMany(self, sqlstr, params_list):
        cursor = self.conn.cursor()
        cursor.executemany(sqlstr, params_list)
        self.conn.commit()
        cursor.close()

    def execQuery(self, sqlstr, params=None):
        cursor = self.conn.cursor()
        if params:
            cursor.execute(sqlstr, params)
        else:
            cursor.execute(sqlstr)
        rows = cursor.fetchall()
        cursor.close()
        return rows

    def close(self):
        if self.conn:
            self.conn.close()
