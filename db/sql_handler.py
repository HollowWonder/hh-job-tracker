import sqlite3
import logging
import pandas as pd
import json
from core.APIparser import VacancyStorage
from config import setup_logger

class InitDataBase():
    db_path: str
    logger: logging.Logger

    MUST_HAVE_TABLES: list[str] = ['vacancies_overview', 'vacancies_details', 'work_format', 'working_hours', 'work_schedule_by_days', 'professional_roles']
    def __init__(self, db_path:str, log_path:str):
        self.db_path = db_path
        self.logger = setup_logger(log_path, log_name="DataBase")
        self._create_tables()
    
    def _create_tables(self) -> None:
        """ automatic checking and creation in the absence of necessary tables """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor: sqlite3.Cursor = conn.cursor()
                if self._check_tables(cursor):
                    self.logger.debug('all tables are in place')
                    return None
                self._create_overview_table(cursor)
                self._create_details_table(cursor)

                ONE_COLUMN_TABLES: dict[str, str] = {
                    'work_format': 'work_format',
                    'working_hours': 'hour_type',
                    'work_schedule_by_days': 'work_day',
                    'professional_roles': 'role_name'
                }
                for table, column in ONE_COLUMN_TABLES.items():
                    self._create_one_column_table(cursor, table, column)

                self.logger.info("tables was created")
        except sqlite3.Error as e:
            self.logger.critical(f"error in creating tables: {e}")

    def _check_tables(self, cursor) -> bool:
        """ checking availability of all tablesб, if all tables are in place, it outputs true """
        cursor.execute(""" SELECT name FROM sqlite_master WHERE type='table' """)
        tables: list[str] = [table[0] for table in cursor.fetchall()]
        if tables == self.MUST_HAVE_TABLES:
            return True
        for table in tables:
            cursor.execute(f""" DROP TABLE {table}""")
        self.logger.debug('database was reseted')
        return False
    
    def _create_overview_table(self, cursor: sqlite3.Cursor) -> None:
        cursor.execute("""CREATE TABLE IF NOT EXISTS vacancies_overview (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            salary_from INTEGER,
            salary_to INTEGER,
            salary_currency TEXT,
            employer_name TEXT NOT NULL,
            area_name TEXT NOT NULL,
            experience TEXT,
            schedule TEXT,
            employment TEXT,
            published_at DATETIME NOT NULL,
            alternate_url TEXT NOT NULL,
            archived BOOLEAN DEFAULT FALSE
        )""")
        
    def _create_details_table(self, cursor: sqlite3.Cursor) -> None:
        cursor.execute("""CREATE TABLE IF NOT EXISTS vacancies_details (
            vacancy_id TEXT NOT NULL,
            salary_mode TEXT,
            salary_frequency TEXT,
            snippet_requirement TEXT,
            snippet_responsibility TEXT,
            FOREIGN KEY (vacancy_id) REFERENCES vacancies_overview(id) ON DELETE CASCADE
        )""")
    
    def _create_one_column_table(self, cursor: sqlite3.Cursor, table_name:  str, column_name: str) -> None:
        cursor.execute(f"""CREATE TABLE IF NOT EXISTS {table_name} (
            vacancy_id TEXT NOT NULL,
            {column_name} TEXT,
            FOREIGN KEY (vacancy_id) REFERENCES vacancies_overview(id) ON DELETE CASCADE
        )""")
    
    def multi_append_to_table(self, table_name: str, data: list) -> None:
        with sqlite3.connect(self.db_path) as conn:
            cursor: sqlite3.Cursor = conn.cursor()
            try:
                cursor.executemany(self.DATA_TYPE[table_name], data)
                conn.commit
            except ValueError as e:
                self.logger.warning("someting went wrong in appending data")
                raise ValueError()
    
    DATA_TYPE: dict[str, str] = {
            'overview': """INSERT INTO vacancies_overview 
                (id, name, salary_from, salary_to, salary_currency, 
                 employer_name, area_name, experience, schedule, employment,
                 published_at, alternate_url, archived)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            
            'details': """INSERT INTO vacancies_details 
                (vacancy_id, salary_mode, salary_frequency, 
                 snippet_requirement, snippet_responsibility)
                VALUES (?, ?, ?, ?, ?)""",
            
            'work_format': """INSERT INTO work_format 
                (vacancy_id, work_format) VALUES (?, ?)""",
            
            'working_hours': """INSERT INTO working_hours 
                (vacancy_id, hour_type) VALUES (?, ?)""",
            
            'work_schedule_by_days': """INSERT INTO work_schedule_by_days 
                (vacancy_id, work_day) VALUES (?, ?)""",
            
            'professional_roles': """INSERT INTO professional_roles 
                (vacancy_id, role_name) VALUES (?, ?)"""
        }
class DataBaseCore(InitDataBase):
    storage: VacancyStorage
    storage_path: str

    overview_data: list[list] = []
    details_data: list[list] = []
    format_data: list[list] = []
    hours_data: list[list] = []
    wsbydays: list[list] = []
    roles_data: list[list] = []
    def __init__(self, db_path: str, log_path:str, storage_path: str):
        super().__init__(db_path= db_path, log_path=log_path)
        self.storage_path = storage_path
    
    def convert_data(self) -> None:
        """ convert and save data to sql database """
        self.logger.info("start converting data")
        self.get_vacancies()
        self.sort_vacancies()
        self.append_data()
    
    def append_data(self) -> None:
        self.multi_append_to_table('overview', self.overview_data)
        self.multi_append_to_table('details', self.details_data)
        self.multi_append_to_table('work_format', self.format_data)
        self.multi_append_to_table('working_hours', self.hours_data)
        self.multi_append_to_table('work_schedule_by_days', self.wsbydays)
        self.multi_append_to_table('professional_roles', self.roles_data)
        self.logger.info("vacancies was added in database")
    
    def get_vacancies(self) -> None:
        """ get vacancies from json storage, if storage is empty will display error """
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as file:
                storage = json.load(file)
                if storage is None:
                    raise Exception("json storage is empty")
                self.storage = storage
                self.logger.info("json storage was uploaded")
        except json.JSONDecodeError as e:
            self.logger.critical("error in connecting to json storage")
            raise json.JSONDecodeError()

    def sort_vacancies(self) -> None:
        """ sort vacancies data on overview, details, work_format, working_hours, work_schedule_by_days and professional_roles """
        try:
            for vacancy_id, data in self.storage.items():
                self.overview_data.append([vacancy_id] + [value for value in data['overview'].values()])
                
                filtered_details = [vacancy_id]
                for details in data['details'].values():
                    if isinstance(details, dict):
                        continue
                    filtered_details.append(details)
                self.details_data.append(filtered_details)

                self.format_data.extend([[vacancy_id, value] for value in data['details'].get('work_format', {}).values() if value])
                self.hours_data.extend([[vacancy_id, value] for value in data['details'].get('working_hours', {}).values() if value])
                self.wsbydays.extend([[vacancy_id, value] for value in data['details'].get('work_schedule_by_days', {}).values() if value])
                self.roles_data.extend([[vacancy_id, value] for value in data['details'].get('professional_roles', {}).values() if value])
        except Exception as e:
            self.logger.warning("something went wrong in sorting vacancies")