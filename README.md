# 高考数据爬取工具

从百度高考公开 API 获取全国各大学专业组列表及各省市录取分数线数据。

基于 [hewguo/gaokao2025](https://github.com/hewguo/gaokao2025) 改造。

## 功能

- 爬取全国 2900+ 所高校基本信息（排名、类型、标签等）
- 爬取各校在指定省份的历年录取分数线（最低分、位次、分差）
- 爬取各校专业分数线（含专业组、选课要求）
- 爬取招生计划（学费、学制、计划招生人数）
- 数据存入 SQLite 数据库
- 自动导出 CSV 文件

## 快速开始

### 1. 编辑配置

修改 `config.py`：

```python
PROVINCES = ["浙江"]        # 目标省份
YEAR_START = 2020           # 起始年份
YEAR_END = 2025             # 结束年份
CURRICULUM = "3+3综合"      # 新高考: "3+3综合"，旧高考: "理科" 或 "文科"
```

### 2. 运行

```bash
# 全量爬取（学校 → 分数线 → 专业分数线 → 招生计划 → 导出CSV）
python getdata2025.py

# 分步运行
python getdata2025.py schools   # 仅爬学校列表
python getdata2025.py scores    # 仅爬学校录取分数线
python getdata2025.py majors    # 仅爬专业分数线（含专业组）
python getdata2025.py plans     # 仅爬招生计划
python getdata2025.py export    # 仅导出 CSV
```

### 3. 输出

- **SQLite 数据库**: `gaokao.sqlite`
- **CSV 文件**: `output/` 目录
  - `college_info.csv` — 学校基本信息
  - `schoolscore.csv` — 录取分数线
  - `majorscore.csv` — 专业分数线（含专业组、选课要求）
  - `college_plan.csv` — 招生计划（含学费、学制）

## 系统设计
### 数据库设计
1. 高校信息表college_info。
```
create table college_info
(
    id           INTEGER
        primary key autoincrement,
    logourl      TEXT, -- logo图片url
    college_name TEXT, -- 高校名称
    rankTypeShow TEXT, -- 排名类型显示
    rankType     TEXT, -- 排名类型
    rank         TEXT, -- 排名
    globalRank   TEXT, -- 全球排名
    uniqueRank   TEXT, -- 唯一排名
    province     TEXT, -- 省份
    city         TEXT, -- 城市
    location     TEXT, -- 地点
    school_type  TEXT, -- 学校类型，综合类、理工类。。
    education    TEXT, -- 学历，本科/专科
    nature       TEXT, -- 办学模式，公办/民办
    batch        TEXT, -- 招生批次
    score_city   TEXT, -- 招生城市
    score_list   TEXT, -- 招生分数线
    tag          TEXT, -- 标签 985、211、强基计划、双一流
    logo         BLOB  -- base64编码后logo图片
);

```
2. 学校简介表college_detail。
```
create table college_detail
(
    id        INTEGER
        primary key autoincrement,
    school_id TEXT,
    name      TEXT,
    detail    TEXT
);
```
3. 录取分数线表schoolscore。
```
create table schoolscore
(
    id            INTEGER
        primary key autoincrement,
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
```
4. 专业分数线表majorscore。
```
create table majorscore
(
    id                    INTEGER
        primary key autoincrement,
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
```
5. 招生计划表college_plan。
```
create table college_plan
(
    id                INTEGER
        primary key autoincrement,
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
    selectSubjects    TEXT
);
```
### 数据获取设计
数据入库部分采用python爬取网络公开数据库。
主程序为getdata2025.py。负责数据的爬取。
dbconn2025.py为数据库连接程序，供主程序调用。

#### dbbconn2025.py
```python
import sqlite3
class DBConn :
conn=None

	def __init__(self):
        # 连接数据库
		self.conn=sqlite3.connect("gaokao2025.sqlite")

	def execSql(self,sqlstr):
		curs=self.conn.cursor()

		curs.execute(sqlstr)

		self.conn.commit()

		curs.close()

	def execQuery(self,sqlstr):
		curs=self.conn.cursor()
		curs.execute(sqlstr)

		rows=curs.fetchall()

		curs.close()

		return rows
```
####  数据获取API
1. 获取学校清单。
```
https://gaokao.baidu.com/gk/gkschool/list?rn=10&pn=

参数说明：
rn---每页显示数量，默认为10
pn---页码，默认为1
```
返回结果：
```json
{
    "data":{
        "pageInfo":{
            "pn":1,
            "rn":2,
            "offset":0,
            "total":2911,
            "resNum":2,
            "hasNext":true
        },
        "ranking":{
            "tHead":[
                "排名说明",
                "大学",
                "2024录取分/位次"
            ],
            "tRow":[
                {
                    "loc":"https://www.baidu.com/10001_%E6%B5%99%E6%B1%9F_%E6%9C%AC%E7%A7%91%E6%8F%90%E5%89%8D%E6%89%B9B%E6%AE%B5_%E6%A0%A1%E5%8F%8B%E4%BC%9A",
                    "logo":"https://static-data.gaokao.cn/upload/logo/31.jpg?t=1732842537",
                    "url_xcx_params":{
                        "xcx_appkey":"97luawUa4at5F5r9N0FTQ2bGgoudzNRk",
                        "xcx_path":"/okam/pages/schoolhome/index",
                        "xcx_query":"tab=intro\u0026word=%E5%8C%97%E4%BA%AC%E5%A4%A7%E5%AD%A6",
                        "xcx_from":"1081000900000000",
                        "default_url":"https://gaokao.baidu.com/okam/pages/schoolhome/index?tab=intro\u0026word=%E5%8C%97%E4%BA%AC%E5%A4%A7%E5%AD%A6"
                    },
                    "h5Url":"https://gaokao.baidu.com/okam/pages/schoolhome/index?tab=intro\u0026word=%E5%8C%97%E4%BA%AC%E5%A4%A7%E5%AD%A6",
                    "college_name":"北京大学",
                    "rankTypeShow":"校友会",
                    "rankType":"1",
                    "rank":"1",
                    "globalRank":"-",
                    "uniqueRank":"1",
                    "province":"北京",
                    "city":"北京市",
                    "location":"北京",
                    "school_type":"综合类",
                    "education":"本科",
                    "nature":"公办",
                    "batch":"本科提前批B段",
                    "score_city":"浙江",
                    "score_list":[
                        "综 707/78"
                    ],
                    "tag":[
                        "双一流",
                        "985",
                        "211",
                        "强基计划"
                    ]
                },
                {
                    "loc":"https://www.baidu.com/10003_%E6%B5%99%E6%B1%9F_%E6%9C%AC%E7%A7%91%E6%8F%90%E5%89%8D%E6%89%B9_%E6%A0%A1%E5%8F%8B%E4%BC%9A",
                    "logo":"https://static-data.gaokao.cn/upload/logo/140.jpg?t=1731483780",
                    "url_xcx_params":{
                        "xcx_appkey":"97luawUa4at5F5r9N0FTQ2bGgoudzNRk",
                        "xcx_path":"/okam/pages/schoolhome/index",
                        "xcx_query":"tab=intro\u0026word=%E6%B8%85%E5%8D%8E%E5%A4%A7%E5%AD%A6",
                        "xcx_from":"1081000900000000",
                        "default_url":"https://gaokao.baidu.com/okam/pages/schoolhome/index?tab=intro\u0026word=%E6%B8%85%E5%8D%8E%E5%A4%A7%E5%AD%A6"
                    },
                    "h5Url":"https://gaokao.baidu.com/okam/pages/schoolhome/index?tab=intro\u0026word=%E6%B8%85%E5%8D%8E%E5%A4%A7%E5%AD%A6",
                    "college_name":"清华大学",
                    "rankTypeShow":"校友会",
                    "rankType":"1",
                    "rank":"2",
                    "globalRank":"-",
                    "uniqueRank":"2",
                    "province":"北京",
                    "city":"北京市",
                    "location":"北京",
                    "school_type":"综合类",
                    "education":"本科",
                    "nature":"公办",
                    "batch":"本科提前批",
                    "score_city":"浙江",
                    "score_list":[
                        "综 707/81"
                    ],
                    "tag":[
                        "双一流",
                        "985",
                        "211",
                        "强基计划"
                    ]
                }
            ],
            "rankDescription":{
                "showTag":"院校排名",
                "title":"院校排名说明",
                "value":[
                    {
                        "text":"数据源为",
                        "type":"text"
                    },
                    {
                        "text":"2024校友会中国大学排名（总榜）",
                        "type":"link",
                        "url":"http://www.chinaxy.com/2022index/news/news.jsp?information_id=10972",
                        "url_di":"f15d47d984e67e81",
                        "url_nsrc":"IlPT2AEptyoA_yixCFOxXnANedT62v3IEQGG_ytQ_zSvlVTte4viZQRAEG3hAn_MJ5DlgTCcfspGg7GdWThznd2Zhu5oxmhNki3vurqpsdHXUcpytdV6O0KTGHlvoq"
                    },
                    {
                        "text":"由",
                        "type":"text"
                    },
                    {
                        "text":"中国教育在线·掌上高考",
                        "type":"link",
                        "url":"https://www.gaokao.cn/",
                        "url_di":"158483f8df7c079e",
                        "url_nsrc":"IlPT2AEptyoA_yixCFOxCGZb8c3JV3T5AAGGQmBT1zW-nE0te4qaUb3"
                    },
                    {
                        "text":"核实整理后在百度公开发布。具体排名信息及计算方式可参考",
                        "type":"text"
                    },
                    {
                        "text":"艾瑞深校友会网",
                        "type":"link",
                        "url":"http://www.cuaa.net/",
                        "url_di":"c13dfa59c4ddbd3f",
                        "url_nsrc":"IlPT2AEptyoA_yixCFOxXnANedT62v3IEQGG_ytF1zf5o5ijva02"
                    },
                    {
                        "text":"。",
                        "type":"text"
                    }
                ]
            }
        },
        "schoolPkOperate":{
            "auto_stretching":{
                "img":"https://b.bdstatic.com/searchbox/image/gcp/20210519/1254195429.jpg",
                "validTime":"5"
            },
            "h5Url":"https://gaokao.baidu.com/okam/pages/school-compare/index",
            "icon":"https://b.bdstatic.com/searchbox/image/gcp/20210525/2104716035.png",
            "url_xcx_params":{
                "xcx_appkey":"97luawUa4at5F5r9N0FTQ2bGgoudzNRk",
                "xcx_from":"1081000900000000",
                "xcx_path":"/okam/pages/school-compare/index",
                "xcx_query":"word="
            }
        }
    },
    "errno":0,
    "msg":"success",
    "qid":"13844448950122249453"
}
```
2. 学校分数线
```
"https://gaokao.baidu.com/gk/gkschool/schoolscore?curriculum=3%2B3综合&"

# 参数说明
curriculum: 3+3综合
school: 学校中文名
province: 省份中文名
year:年份

```
返回结果:
```json
{
    "data":{
        "school_score":{
            "title":"录取分数线",
            "options":[
                {
                    "text":"浙江"
                },
                {
                    "text":"2024"
                },
                {
                    "text":"3+3综合"
                }
            ],
            "titles":[
                {
                    "text":"批次/招生类型",
                    "fields":"batchName,enrollType"
                },
                {
                    "text":"最低分",
                    "fields":"minScore"
                },
                {
                    "text":"位次",
                    "fields":"minScoreOrder"
                }
            ],
            "dataList":[
                {
                    "loc":"http://dps.baidu.com/data/education_college_admission_score/ef7122cd129c4608840a165791ac0d14_education_college_admission_score_aladdin",
                    "legalName":"浙江大学",
                    "province":"浙江",
                    "year":"2024",
                    "curriculum":"综合",
                    "batchName":"平行录取一段",
                    "enrollType":"普通类",
                    "minScore":"664",
                    "minScoreOrder":"6791",
                    "minCha":"172",
                    "enrollNum":""
                }
            ],
            "isNewGK":true,
            "showType":"0",
            "score_msg":"分数未公布或未招生，请切换其它选项查看",
            "pageInfo":{
                "pn":1,
                "rn":20,
                "offset":0,
                "total":1,
                "resNum":1,
                "hasNext":false
            },
            "h5Url":"https://gaokao.baidu.com/okam/pages/schoolhome/index?anchor=school\u0026curriculum=3%2B3%E7%BB%BC%E5%90%88\u0026gkfrom=card\u0026province=%E6%B5%99%E6%B1%9F\u0026tab=score\u0026word=%E6%B5%99%E6%B1%9F%E5%A4%A7%E5%AD%A6\u0026year=2024",
            "url_xcx_params":{
                "xcx_appkey":"97luawUa4at5F5r9N0FTQ2bGgoudzNRk",
                "xcx_path":"/okam/pages/schoolhome/index",
                "xcx_query":"anchor=school\u0026curriculum=3%2B3%E7%BB%BC%E5%90%88\u0026gkfrom=card\u0026province=%E6%B5%99%E6%B1%9F\u0026tab=score\u0026word=%E6%B5%99%E6%B1%9F%E5%A4%A7%E5%AD%A6\u0026year=2024",
                "xcx_from":"1081000900000000"
            }
        }
    },
    "errno":0,
    "msg":"success",
    "qid":"7239057243511025892"
}
```
3. 专业分数
```
https://gaokao.baidu.com/gk/gkschool/majorscore?rn=10&curriculum=&subject=&sortType&version=2&needFilter=1&school=宁波大学&province=浙江&year=2024&pn=1

# 参数说明
rn: 获取数量
pn-第几条记录开始，
query-中文学校名，province-省，year-年份,curriculum-课程类型,3+3综合,rn-每页记录数
```

4. 招生计划
```
https://gaokao.baidu.com/gk/gkschool/getrecruitingscheme?curriculum=3%2B3综合
# 参数说明
rn: 获取数量
pn-第几条记录开始，
query-中文学校名，province-省，year-年份,curriculum-课程类型,3+3综合,rn-每页记录数

```

#### 程序接口
- insertSchoolScore
数据插入数据库接口
- getAllSchool
获取所有学校
- insertSchoolScore
获取所有学校分数线
- getMajorScoreNear5Byhread
通过5个线程获取专业分数线
- getCollegePlan
获取获取招生计划
#### 运行测试环境
python3.9.20

### 主程序设计
#### 大学信息
![大学信息](image.png)
#### 大学招生信息
![招生信息](image-1.png)
#### 专业录取信息
![专业录取信息](image-2.png)
#### 招生计划
![招生计划](image-3.png)


## Jiang

### 改造内容

| 原版问题 | 改造后 |
|----------|--------|
| 数据库路径硬编码为 Mac 路径 | 自动使用项目目录下的 `gaokao.sqlite` |
| 省份硬编码为"浙江" | `config.py` 中可配置任意省份列表 |
| 没有自动建表 | 首次运行自动创建所有表和索引 |
| SQL 拼接不安全 | 改用参数化查询 `?` 占位符 |
| 无 CSV 导出 | 自动导出 4 个 CSV 文件到 `output/` 目录 |
| 无错误重试 | 3 次重试 + 指数退避 |
| 无请求限流 | 可配置的请求间隔（默认 0.8s） |

### 使用方法

**1. 编辑配置** `config.py`：

```python
PROVINCES = ["浙江"]        # 改成你需要的省份
YEAR_START = 2020           # 起始年份
YEAR_END = 2025             # 结束年份
CURRICULUM = "3+3综合"      # 新高考用这个，旧高考改为 "理科" 或 "文科"
```

**2. 运行**：

```bash
cd d:\projects\gaokao-data

# 爬取全部数据（学校 -> 分数线 -> 专业分数线 -> 招生计划 -> 导出CSV）
python getdata2025.py

# 或分步运行
python getdata2025.py schools   # 仅爬学校列表
python getdata2025.py scores    # 仅爬学校录取分数线
python getdata2025.py majors    # 仅爬专业分数线（含专业组）
python getdata2025.py plans     # 仅爬招生计划
python getdata2025.py export    # 仅导出 CSV
```

### 输出数据

- **SQLite 数据库**：`gaokao.sqlite`（4 张表）
- **CSV 文件**：`output/` 目录下 4 个文件
  - `college_info.csv` - 学校基本信息
  - `schoolscore.csv` - 各校录取分数线
  - `majorscore.csv` - 专业分数线（含专业组、选课要求）
  - `college_plan.csv` - 招生计划（含学费、学制）

### 测试结果（20 所学校 x 浙江 x 2024 年）

- 学校列表: 20 条
- 学校分数线: 33 条
- 专业分数线: 251 条（含选课要求、专业组信息）
- 招生计划: 305 条

全量爬取约 2900+ 所学校，预计需要几小时。建议可以先修改 `MAX_SCHOOLS = 100` 试跑一小批。