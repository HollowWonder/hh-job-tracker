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

DFS_TYPE: TypeAlias = dict[str, pd.DataFrame]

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
    
    def get_dataframes(self) -> DFS_TYPE:
        try:
            with sqlite3.connect(self.db_path) as conn:
                dataframes: DFS_TYPE = {}
                for table in MHT:
                    dataframes[table] = pd.read_sql_query(f'select * from {table}', con=conn)
                self.logger.debug('dataframes was received')
                return dataframes
        except pd.errors.DatabaseError as e:
            self.logger.critical(f'error in getting dataframe: {e}')
            raise pd.errors.DatabaseError
        except Exception as e:
            self.logger.critical(f'something went wrong {e}')
            raise Exception
    
    def apply_filters(self, dataframes: DFS_TYPE,
                    filters: dict[str, Any],
                    sort_by: str = 'salary_from',
                    sort_type: bool = False) -> DFS_TYPE:
        """ args:
                - filters: dict with all filter
                - sort_by: column by which the rows will be sorted, like 'column ASC/DESC'
                - sort_type: True/False mean: from smallest to largest/largest to smallest """
        if self.check_filters(dataframes, filters) is False:
            self.logger.error('filter is incorrect')
            raise ValueError
        try:
            current_df: pd.DataFrame = dataframes['vacancies_overview'] 
            for field, value in filters.items():
                if field not in current_df.columns:
                    for dataframe in list(dataframes.values()):
                        if field in list(dataframe.columns):
                            current_df = dataframe
                df: pd.DataFrame
                if isinstance(value, (str, int, float)):
                    df = current_df[current_df[field] == value]
                elif isinstance(value, tuple) and len(value) == 2:
                    df = current_df[(current_df[field] >= value[0]) & (current_df[field] <= value[1])]
                elif isinstance(value, list):
                    df = current_df[current_df[field].isin(value)]
                else:
                    self.logger.warning(f'wrong type of {field}: {value}')
            df = df.sort_values(by=sort_by, ascending=sort_type)
            return df
        except Exception as e:
            self.logger.debug(f'something went wrong: {e}')
            raise Exception
    
    def check_filters(self, dataframes: DFS_TYPE, filters: dict[str, Any]) -> bool:
        filter_params: list[str] = list(filters.keys())
        dfs_params: list = []
        for dataframe in list(dataframes.values()):
            dfs_params.extend(list(dataframe.columns))
        if all(params in dfs_params for params in filter_params) is False:
            self.logger.error('wrong parameter name in filters')
            raise ValueError
        

