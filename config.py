# -*- coding: utf-8 -*-

# ====== 用户配置 ======

# 目标省份列表（你想查哪些省的录取数据就写哪些）
# 可选值：北京, 天津, 河北, 山西, 内蒙古, 辽宁, 吉林, 黑龙江,
#         上海, 江苏, 浙江, 安徽, 福建, 江西, 山东, 河南,
#         湖北, 湖南, 广东, 广西, 海南, 重庆, 四川, 贵州,
#         云南, 西藏, 陕西, 甘肃, 青海, 宁夏, 新疆
PROVINCES = ["浙江"]

# 要爬取的年份范围（含首尾）
YEAR_START = 2020
YEAR_END = 2025

# 课程类型（新高考 3+3 综合 / 旧高考用 理科 或 文科）
CURRICULUM = "3+3综合"

# 每次 API 请求的间隔秒数（避免被封，建议 >= 0.5）
REQUEST_DELAY = 1

# 并发线程数（用于专业分数线爬取，建议 3-5）
THREAD_COUNT = 3

# 每页获取条数
PAGE_SIZE = 20

# 数据库文件名（存放在项目目录下）
DB_FILE = "gaokao.sqlite"

# 是否在爬取完成后自动导出 CSV
AUTO_EXPORT_CSV = True

# CSV 导出目录
CSV_OUTPUT_DIR = "output"

# 是否下载学校 logo 图片（会显著增加爬取时间）
DOWNLOAD_LOGOS = False

# 学校列表查询：从第几页开始（用于断点续爬，1 表示从头开始）
SCHOOL_LIST_START_PAGE = 1

# 学校列表查询：最多爬取多少所学校（0 表示全部）
MAX_SCHOOLS = 100
