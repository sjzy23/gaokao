# -*- coding: utf-8 -*-
"""
高考数据爬取脚本 - 定制版
从百度高考 API 获取各大学专业组列表及各省市录取分数线

用法:
    python getdata2025.py              # 按 config.py 配置爬取全部数据
    python getdata2025.py schools      # 仅爬取学校列表
    python getdata2025.py scores       # 仅爬取学校录取分数线
    python getdata2025.py majors       # 仅爬取专业分数线（含专业组）
    python getdata2025.py plans        # 仅爬取招生计划
    python getdata2025.py export       # 仅导出 CSV
"""

import json
import os
import sys
import threading
import time
from datetime import datetime
from urllib.parse import quote

import requests

from config import (
    AUTO_EXPORT_CSV,
    CURRICULUM,
    DOWNLOAD_LOGOS,
    MAX_SCHOOLS,
    PAGE_SIZE,
    PROVINCES,
    REQUEST_DELAY,
    SCHOOL_LIST_START_PAGE,
    THREAD_COUNT,
    YEAR_END,
    YEAR_START,
)
from dbconn2025 import DBConn

BASE_URL = "https://gaokao.baidu.com/gk/gkschool"

session = requests.Session()
session.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Referer": "https://gaokao.baidu.com/",
    }
)

_print_lock = threading.Lock()


def log(msg):
    with _print_lock:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def safe_request(url, max_retries=3):
    for attempt in range(max_retries):
        try:
            resp = session.get(url, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            if data.get("errno") != 0:
                log(f"  API error (errno={data.get('errno')}): {url}")
                return None
            return data
        except requests.exceptions.RequestException as e:
            wait = (attempt + 1) * 2
            log(f"  Request failed (attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                log(f"  Retrying in {wait}s...")
                time.sleep(wait)
    return None


# ====================== 学校列表 ======================


def fetch_school_page(page_no, page_size=10):
    url = f"{BASE_URL}/list?rn={page_size}&pn={page_no}"
    data = safe_request(url)
    if data:
        return data["data"]["ranking"]["tRow"]
    return []


def save_school(db, school_info):
    fields = [
        "college_name",
        "rankTypeShow",
        "rankType",
        "rank",
        "globalRank",
        "uniqueRank",
        "province",
        "city",
        "location",
        "school_type",
        "education",
        "nature",
        "batch",
        "score_city",
        "score_list",
        "tag",
    ]

    values = {}
    for f in fields:
        val = school_info.get(f, "")
        if isinstance(val, (list, dict)):
            val = json.dumps(val, ensure_ascii=False)
        values[f] = str(val)

    values["logourl"] = school_info.get("logo", "")

    columns = list(values.keys())
    placeholders = ", ".join(["?"] * len(columns))
    col_str = ", ".join(columns)
    sql = f"INSERT INTO college_info ({col_str}) VALUES ({placeholders})"
    db.execSql(sql, tuple(values[c] for c in columns))


def crawl_all_schools():
    log("===== 开始爬取学校列表 =====")
    db = DBConn()
    db.init_tables()

    page_no = SCHOOL_LIST_START_PAGE
    total_count = 0

    while True:
        schools = fetch_school_page(page_no)
        if not schools:
            break

        for school in schools:
            save_school(db, school)
            total_count += 1
            if MAX_SCHOOLS > 0 and total_count >= MAX_SCHOOLS:
                break

        log(f"  第 {page_no} 页完成，累计 {total_count} 所学校")

        if MAX_SCHOOLS > 0 and total_count >= MAX_SCHOOLS:
            break

        time.sleep(REQUEST_DELAY)
        page_no += 1

    db.close()
    log(f"===== 学校列表爬取完成，共 {total_count} 所 =====")
    return total_count


# ====================== 学校录取分数线 ======================


def fetch_school_score(school_name, province, year, curriculum=CURRICULUM):
    encoded_curriculum = quote(curriculum)
    url = (
        f"{BASE_URL}/schoolscore"
        f"?curriculum={encoded_curriculum}"
        f"&school={quote(school_name)}"
        f"&province={quote(province)}"
        f"&year={year}"
    )
    data = safe_request(url)
    if data:
        try:
            return data["data"]["school_score"]["dataList"]
        except (KeyError, TypeError):
            return None
    return None


def crawl_school_scores():
    log("===== 开始爬取学校录取分数线 =====")
    db = DBConn()
    db.init_tables()

    schools = db.execQuery("SELECT DISTINCT college_name FROM college_info ORDER BY id")
    if not schools:
        log("  错误：没有学校数据，请先运行 schools 命令")
        db.close()
        return

    fields = [
        "legalName",
        "province",
        "year",
        "curriculum",
        "batchName",
        "enrollType",
        "minScore",
        "minScoreOrder",
        "minCha",
        "enrollNum",
    ]

    total = 0
    for idx, (school_name,) in enumerate(schools, 1):
        for province in PROVINCES:
            for year in range(YEAR_END, YEAR_START - 1, -1):
                scores = fetch_school_score(school_name, province, year)
                if not scores:
                    continue

                for score in scores:
                    if score.get("year") != str(year):
                        continue
                    values = []
                    for f in fields:
                        values.append(str(score.get(f, "")))

                    placeholders = ", ".join(["?"] * len(fields))
                    col_str = ", ".join(fields)
                    sql = f"INSERT INTO schoolscore ({col_str}) VALUES ({placeholders})"
                    db.execSql(sql, tuple(values))
                    total += 1

                time.sleep(REQUEST_DELAY)

        if idx % 50 == 0:
            log(f"  已处理 {idx}/{len(schools)} 所学校，累计 {total} 条分数线")

    db.close()
    log(f"===== 学校录取分数线爬取完成，共 {total} 条 =====")


# ====================== 专业分数线 ======================


def fetch_major_scores_page(school_name, province, year, pn=1, rn=PAGE_SIZE):
    url = (
        f"{BASE_URL}/majorscore"
        f"?rn={rn}&curriculum=&subject=&sortType&version=2&needFilter=1"
        f"&school={quote(school_name)}"
        f"&province={quote(province)}"
        f"&year={year}"
        f"&pn={pn}"
    )
    data = safe_request(url)
    if data:
        try:
            return data["data"]["major_score"]["dataList"]
        except (KeyError, TypeError):
            return None
    return None


def crawl_major_scores_for_school(school_name, province, year, db):
    fields = [
        "legalName",
        "majorName",
        "province",
        "year",
        "curriculum",
        "batchName",
        "tags",
        "minScore",
        "minScoreOrder",
        "simpleMajorName",
        "majorNameDesc",
        "simplifySpecialCourse",
        "specialCourse",
        "majorGroup",
    ]

    pn = 1
    count = 0
    while True:
        majors = fetch_major_scores_page(school_name, province, year, pn)
        if not majors:
            break

        if majors[0].get("year") != str(year):
            break

        for major in majors:
            values = []
            for f in fields:
                val = major.get(f, "")
                if isinstance(val, (list, dict)):
                    val = json.dumps(val, ensure_ascii=False)
                values.append(str(val))

            placeholders = ", ".join(["?"] * len(fields))
            col_str = ", ".join(fields)
            sql = f"INSERT INTO majorscore ({col_str}) VALUES ({placeholders})"
            db.execSql(sql, tuple(values))
            count += 1

        if len(majors) < PAGE_SIZE:
            break
        pn += 1
        time.sleep(REQUEST_DELAY)

    return count


def _worker_major_scores(school_names, province, thread_id):
    db = DBConn()
    total = 0
    for school_name in school_names:
        for year in range(YEAR_END, YEAR_START - 1, -1):
            cnt = crawl_major_scores_for_school(school_name, province, year, db)
            total += cnt
            time.sleep(REQUEST_DELAY)
        log(f"  [线程{thread_id}] {school_name} - {province} 完成 ({total} 条)")
    db.close()
    return total


def crawl_major_scores():
    log("===== 开始爬取专业分数线（含专业组） =====")
    db = DBConn()
    db.init_tables()

    schools = db.execQuery("SELECT DISTINCT college_name FROM college_info ORDER BY id")
    if not schools:
        log("  错误：没有学校数据，请先运行 schools 命令")
        db.close()
        return

    school_names = [s[0] for s in schools]
    db.close()

    for province in PROVINCES:
        log(f"  处理省份: {province}")

        chunks = [[] for _ in range(THREAD_COUNT)]
        for i, name in enumerate(school_names):
            chunks[i % THREAD_COUNT].append(name)

        threads = []
        for t_id in range(THREAD_COUNT):
            if not chunks[t_id]:
                continue
            t = threading.Thread(
                target=_worker_major_scores,
                args=(chunks[t_id], province, t_id),
            )
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

    log("===== 专业分数线爬取完成 =====")


# ====================== 招生计划 ======================


def fetch_college_plan_page(school_name, province, year, pn=0, rn=50):
    encoded_curriculum = quote(CURRICULUM)
    url = (
        f"{BASE_URL}/getrecruitingscheme"
        f"?curriculum={encoded_curriculum}"
        f"&query={quote(school_name)}"
        f"&province={quote(province)}"
        f"&year={year}"
        f"&pn={pn}&rn={rn}"
    )
    data = safe_request(url)
    if data:
        try:
            return data["data"]["list"]
        except (KeyError, TypeError):
            return None
    return None


def crawl_college_plans():
    log("===== 开始爬取招生计划 =====")
    db = DBConn()
    db.init_tables()

    schools = db.execQuery("SELECT DISTINCT college_name FROM college_info ORDER BY id")
    if not schools:
        log("  错误：没有学校数据，请先运行 schools 命令")
        db.close()
        return

    fields = [
        "major_name",
        "province",
        "curriculum",
        "category",
        "year",
        "batch_name",
        "enroll_num",
        "tuition",
        "lengthOfSchooling",
        "selectSubjects",
        "majorGroup",
    ]

    total = 0
    for idx, (school_name,) in enumerate(schools, 1):
        for province in PROVINCES:
            for year in range(YEAR_END, YEAR_START - 1, -1):
                pn = 0
                rn = 50
                while True:
                    plans = fetch_college_plan_page(school_name, province, year, pn, rn)
                    if not plans:
                        break

                    for plan in plans:
                        values = [school_name]
                        for f in fields:
                            val = plan.get(f, "")
                            if isinstance(val, (list, dict)):
                                val = json.dumps(val, ensure_ascii=False)
                            values.append(str(val))

                        all_fields = ["legalName"] + fields
                        placeholders = ", ".join(["?"] * len(all_fields))
                        col_str = ", ".join(all_fields)
                        sql = f"INSERT INTO college_plan ({col_str}) VALUES ({placeholders})"
                        db.execSql(sql, tuple(values))
                        total += 1

                    if len(plans) < rn:
                        break
                    pn += rn
                    time.sleep(REQUEST_DELAY)

        if idx % 50 == 0:
            log(f"  已处理 {idx}/{len(schools)} 所学校，累计 {total} 条招生计划")

    db.close()
    log(f"===== 招生计划爬取完成，共 {total} 条 =====")


# ====================== CSV 导出 ======================


def export_csv():
    import csv

    from config import CSV_OUTPUT_DIR

    log("===== 开始导出 CSV =====")
    db = DBConn()
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), CSV_OUTPUT_DIR)
    os.makedirs(output_dir, exist_ok=True)

    tables = {
        "college_info": {
            "sql": "SELECT college_name, rankTypeShow, rank, province, city, school_type, education, nature, batch, tag FROM college_info ORDER BY CAST(rank AS INTEGER)",
            "headers": [
                "学校名称",
                "排名类型",
                "排名",
                "省份",
                "城市",
                "学校类型",
                "学历",
                "办学性质",
                "批次",
                "标签",
            ],
        },
        "schoolscore": {
            "sql": "SELECT legalName, province, year, curriculum, batchName, enrollType, minScore, minScoreOrder, minCha, enrollNum FROM schoolscore ORDER BY legalName, province, year DESC",
            "headers": [
                "学校名称",
                "省份",
                "年份",
                "课程类型",
                "批次",
                "招生类型",
                "最低分",
                "最低位次",
                "分差",
                "录取人数",
            ],
        },
        "majorscore": {
            "sql": "SELECT legalName, majorName, province, year, curriculum, batchName, tags, minScore, minScoreOrder, majorGroup, specialCourse, simplifySpecialCourse FROM majorscore ORDER BY legalName, province, year DESC, CAST(minScore AS INTEGER) DESC",
            "headers": [
                "学校名称",
                "专业名称",
                "省份",
                "年份",
                "课程类型",
                "批次",
                "标签",
                "最低分",
                "最低位次",
                "专业组",
                "选课要求",
                "简化选课要求",
            ],
        },
        "college_plan": {
            "sql": "SELECT legalName, major_name, province, curriculum, category, year, batch_name, enroll_num, tuition, lengthOfSchooling, selectSubjects, majorGroup FROM college_plan ORDER BY legalName, province, year DESC",
            "headers": [
                "学校名称",
                "专业名称",
                "省份",
                "课程类型",
                "类别",
                "年份",
                "批次",
                "计划招生",
                "学费",
                "学制",
                "选课要求",
                "专业组",
            ],
        },
    }

    for table_name, info in tables.items():
        rows = db.execQuery(info["sql"])
        if not rows:
            log(f"  {table_name}: 无数据，跳过")
            continue

        filepath = os.path.join(output_dir, f"{table_name}.csv")
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(info["headers"])
            writer.writerows(rows)

        log(f"  {table_name}: {len(rows)} 条 -> {filepath}")

    db.close()
    log("===== CSV 导出完成 =====")


# ====================== 主入口 ======================


def run_all():
    start = datetime.now()
    log("========== 高考数据爬取开始 ==========")
    log(f"配置: 省份={PROVINCES}, 年份={YEAR_START}-{YEAR_END}, 课程={CURRICULUM}")
    log(f"      线程数={THREAD_COUNT}, 请求间隔={REQUEST_DELAY}s")

    db = DBConn()
    db.init_tables()
    db.close()

    crawl_all_schools()
    crawl_school_scores()
    crawl_major_scores()
    crawl_college_plans()

    if AUTO_EXPORT_CSV:
        export_csv()

    elapsed = datetime.now() - start
    log(f"========== 全部完成，总耗时: {elapsed} ==========")


def main():
    if len(sys.argv) < 2:
        run_all()
        return

    db = DBConn()
    db.init_tables()
    db.close()

    cmd = sys.argv[1].lower()
    if cmd == "schools":
        crawl_all_schools()
    elif cmd == "scores":
        crawl_school_scores()
    elif cmd == "majors":
        crawl_major_scores()
    elif cmd == "plans":
        crawl_college_plans()
    elif cmd == "export":
        export_csv()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
