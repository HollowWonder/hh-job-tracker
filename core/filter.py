import pandas as pd
import sqlite3
import logging
from typing import Any, TypeAlias
from config import setup_logger
from db.sql_handler import InitDataBase

MHT = InitDataBase.MUST_HAVE_TABLES

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', 100)
pd.set_option('display.width', 1000)

class Filter():
    """ The purpose of the class is to interact with the database in order to get a filtered dataframe/table 
    
        func:
            get_dataframes: getting dataframe of all tables in database
            apply_filters: applies filters on table or tables in database/dataframe """
    logger: logging.Logger
    db_path: str

    df: pd.DataFrame
    def __init__(self, db_path: str, log_path: str) -> None:
        self.db_path = db_path
        self.logger = setup_logger(log_path, log_name='filter')
    
    def get_merge_dataframe(self) -> pd.DataFrame:
        try:
            with sqlite3.connect(self.db_path) as conn:
                dataframe: pd.DataFrame = pd.read_sql_query("""SELECT 
                        vo.id, vo.name, vo.salary_from, vo.salary_to, vo.salary_currency,
                        vo.employer_name, vo.area_name, vo.experience, vo.schedule, vo.employment,
                        vo.published_at, vo.alternate_url, vo.archived,
                        vd.salary_mode, vd.salary_frequency, vd.snippet_requirement, vd.snippet_responsibility,
                        GROUP_CONCAT(wf.work_format, ',') AS work_formats,
                        GROUP_CONCAT(wh.hour_type, ',') AS working_hours,
                        GROUP_CONCAT(wsbd.work_day, ',') AS work_schedule_by_days,
                        GROUP_CONCAT(pr.role_name, ',') AS professional_roles
                    FROM vacancies_overview vo
                    LEFT JOIN vacancies_details vd ON vo.id = vd.vacancy_id
                    LEFT JOIN work_format wf ON vo.id = wf.vacancy_id
                    LEFT JOIN working_hours wh ON vo.id = wh.vacancy_id
                    LEFT JOIN work_schedule_by_days wsbd ON vo.id = wsbd.vacancy_id
                    LEFT JOIN professional_roles pr ON vo.id = pr.vacancy_id
                    GROUP BY vo.id""", con=conn)
                self.logger.debug('dataframe was received')
                return dataframe
        except pd.errors.DatabaseError as e:
            self.logger.critical(f'error in getting dataframe: {e}')
            raise pd.errors.DatabaseError
        except Exception as e:
            self.logger.critical(f'something went wrong {e}')
            raise Exception
    
    def apply_filters(self, dataframe: pd.DataFrame,
                    filters: dict[str, Any],
                    sort_by: str = 'salary_from',
                    sort_type: bool = False) -> pd.DataFrame:
        """ args:
                - filters: dict with all filter
                - sort_by: column by which the rows will be sorted, like 'column ASC/DESC'
                - sort_type: True/False mean: from smallest to largest/largest to smallest """
        self.check_filters(dataframe, filters)
        try:
            for field, value in filters.items():
                df: pd.DataFrame = dataframe
                if isinstance(value, (int, float)):
                    # param of database = int value
                    df = df[df[field] == value]
                elif isinstance(value, str):
                    # param of database contains str value
                    df = df[df[field].str.contains(value, na=False)]
                elif isinstance(value, tuple) and len(value) == 2:
                    # param of database in range (value[0] to va;ue[1])
                    if value[0] is None:
                        df = df[df[field] <= value[1]]
                    elif value[1] is None:
                        df = df[df[field] >= value[0]]
                    else:
                        df = df[(df[field] >= value[0]) & (df[field] <= value[1])]
                else:
                    self.logger.warning(f'wrong type of {field}: {value}')
            df = df.sort_values(by=sort_by, ascending=sort_type)
            return df
        except Exception as e:
            self.logger.debug(f'something went wrong: {e}')
            raise Exception
    
    def check_filters(self, dataframe: pd.DataFrame, filters: dict[str, Any]) -> None:
        filter_params: list[str] = list(filters.keys())
        df_params: list = list(dataframe.columns)
        if all(params in df_params for params in filter_params) is False:
            self.logger.error('wrong parameter name in filters')
            raise ValueError
        