from pathlib import Path
import logging
import logging.config

logging.getLogger("httpx").disabled = True
logging.getLogger("httpcore").disabled = True

SETTINGS: dict[str, str] = {
    "MAIN_CURRENCY": "USD",
    "FILTER": {
        "salary_from": [100, None],
        "salary_to": [1000,2000],
        "experience": "Нет опыта",
    },
    "API_PARAMS": {
        'area': 113,
        'per_page': 100,
        'industry': 7,
        'page': 0
    }
}
""" all another params for search vacancy you can find on:
        1. https://api.hh.ru/openapi/redoc#tag/Poisk-vakansij
        2. https://api.hh.ru/dictionaries, but there not always correct info
    all params for filter you can find in structure of database in database or in comments of script db/sql_handler. In order to use the filter without problems, I recommend reading the comments in core/filter.py """


class Project:
    def __init__(self) -> None:
        self.base_dir: Path = Path(__file__).parent
        self._init_paths()
        self._create_directories()
    
    def _init_paths(self) -> None:
        """ initialization directories and files paths """
        self.tests_dir: Path = self.base_dir / "tests"
        self.testdata: Path = self.tests_dir / "testdata.json"

        self.data_dir: Path = self.base_dir / "data"

        self.logs_dir: Path = self.data_dir / "logs"
        self.charts_dir: Path = self.data_dir / "charts"
        self.tmp_dir: Path = self.data_dir / "tmp"

        self.db_file: Path = self.data_dir / "database.db"
        self.vacancies_json: Path = self.data_dir / "vacancies.json"
        self.tmpdb_file: Path = self.tmp_dir / "tmpdb.db"
        self.overview_cvs: Path = self.tmp_dir / "overview.csv"
        self.details_cvs: Path = self.tmp_dir / "details.csv"
    def _create_directories(self) -> None:
        """ Creating directories """
        directories: list[Path] = [self.data_dir, self.logs_dir, self.charts_dir, self.tmp_dir]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    def get_str_paths(self) -> dict[str, str]:
        return {
            'base': str(self.base_dir),
            'tests': str(self.tests_dir),
            'data': str(self.data_dir),
            'logs': str(self.logs_dir),
            'charts': str(self.charts_dir),
            'database': str(self.db_file),
            'vacancies': str(self.vacancies_json),
            'testdata': str(self.testdata),
            'tmp': str(self.tmp_dir),
            'overview': str(self.overview_cvs),
            'details': str(self.details_cvs),
            'tmpdb': str(self.tmpdb_file)
        }


""" configuration for logs """
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': True, # True/False - enable/disable exists loggers
    'formatters': {
        'file_formatter': { # format for log files 
            'format': '[%(asctime)s - %(name)s - %(levelname)s]: %(message)s',
            'datafmt': '%Y-%m-%d %H:%M:%S'
        },
        'console_formatter': { # format for console output logs
            'format': '[%(levelname)s]: %(message)s'
        }
    },
    'handlers': {
        'file_handler': { # config for log files
        'class': 'logging.handlers.RotatingFileHandler',
        'formatter': 'file_formatter'
        },
        'console_handler': { # config for console logs
            'class': 'logging.StreamHandler',
            'formatter': 'console_formatter'
        }
    },
    'root': {
        'handlers': ['file_handler', 'console_handler'],
        'level': 'DEBUG'
    }
}
def setup_logger(file_path: str,
                log_name: "",
                file_name: str = "app",
                file_log_level: int = logging.DEBUG,
                console_log_level: int = logging.INFO,
                maxBytes: float = 1024*1024*5,
                backupCount: int = 3) -> logging.Logger:
    """ setup logger and getting it

        args:
            - file_path: path to directory with logs
        
        optional args:
            - file_name: set name for logs and their file. Name will 
            - file_log_level: set level for file logs
            - console_log_level: set level for console logs
            - maxBytes: set max size for file logs
            - backupCount: set count of log backups
    """
    """ logging settings for not saving httpx logs """
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("h11").setLevel(logging.WARNING)
    
    try:
        handlers = LOGGING_CONFIG['handlers']
        handlers['console_handler']['level'] = console_log_level

        file_handler = handlers['file_handler']
        file_handler['filename'] = f"{file_path}/{file_name}.log"
        file_handler['maxBytes'] = maxBytes
        file_handler['backupCount'] = backupCount

        logging.config.dictConfig(LOGGING_CONFIG)

        log_name = log_name if log_name != "" else file_name
        logger = logging.getLogger(log_name)
        return logger
    except Exception as e:
        raise Exception(f"error in setting logs: {e}")
