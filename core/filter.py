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
    tmpdb_path: str
    overview_path: str
    details_path: str

    df: pd.DataFrame
    def __init__(self, db_path: str, log_path: str, tmpdb_path: str, overview_path: str, details_path: str) -> None:
        self.db_path = db_path
        self.tmpdb_path = tmpdb_path
        self.overview_path = overview_path
        self.details_path = details_path
        self.logger = setup_logger(log_path, log_name='filter')
    
    def get_merge_dataframe(self) -> pd.DataFrame:
        try:
            with sqlite3.connect(self.db_path) as conn:
                dataframe: pd.DataFrame = pd.read_sql_query("""SELECT 
                        vo.id, vo.name, vo.salary_from, vo.salary_to, vo.salary_currency,
                        vo.employer_name, vo.area_name, vo.experience, vo.schedule, vo.employment,
                        vo.published_at, vo.alternate_url, vo.archived,
                        vd.salary_mode, vd.salary_frequency, vd.snippet_requirement, vd.snippet_responsibility
                    FROM vacancies_overview vo
                    LEFT JOIN vacancies_details vd ON vo.id = vd.vacancy_id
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
                elif isinstance(value, list) and len(value) == 2:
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
    
    def split_df_merged_to_data(self, df: pd.DataFrame) -> None:
        """ split merged dataframe to dict with list of data """
        try:
            data: dict[str, pd.DataFrame] = {
                'vacancies_overview': df[['id', 'name', 'salary_from', 'salary_to', 'salary_currency', 'employer_name', 'area_name', 'experience', 'schedule', 'employment', 'published_at', 'alternate_url', 'archived']],
                'vacancies_details': df[['id', 'salary_mode', 'salary_frequency', 'snippet_requirement', 'snippet_responsibility']]
            }
            data.get('vacancies_overview').to_csv(self.overview_path, index=False, encoding='utf-8')
            data.get('vacancies_details').to_csv(self.details_path, index=False, encoding='utf-8')

            with sqlite3.connect(self.tmpdb_path) as conn:
                data.get('vacancies_overview').to_sql('vacancies_overview', con=conn, if_exists='replace', index=False)
                data.get('vacancies_details').to_sql('vacancies_details', con=conn, if_exists='replace', index= False)
            self.logger.debug(f'filltered database was saved in {self.tmpdb_path} and ( overview - {self.overview_path}, details - {self.details_path})')
        except Exception as e:
            self.logger.error(f'something went wrong in split filltered dataframe: {e}')
            raise Exception

        