import httpx
import logging
import fake_useragent
import sqlite3
import pandas as pd
import json
from datetime import datetime
from typing import Any, Optional, TypedDict, TypeAlias
from config import setup_logger

def get_json_element(directory: dict, element_name: str = "name") -> str:
        """ safe getting name from directory """
        default_name: str = "None"
        try:
            return directory.get(element_name).replace('\xa0', ' ')
        except:
            return default_name

class VacancyOverview(TypedDict):
    name: str
    employer: str
    area: str
    alternate_url: str
    archived: bool = False
    salary_from: Optional[int] = None
    salary_to: Optional[int] = None
    salary_currency: Optional[str] = None
    experience: Optional[str] = None
    schedule: Optional[str] = None
    employment: Optional[str] = None
    published_at: Optional[datetime] = None
    alternate_url: str
    archived: bool = False

class VacancyDetails(TypedDict, total=False):
    salary_mode: Optional[str]
    salary_frequency: Optional[str]
    requirement: Optional[str]
    responsibility: Optional[str]
    work_formats: dict[str, str]
    working_hours: dict[str, str]
    work_schedule_by_days: dict[str, str]
    professional_roles: dict[str, str]

class VacancyData(TypedDict, total=False):
    overview: VacancyOverview
    details: VacancyDetails

VacancyStorage: TypeAlias = dict[str, VacancyData]

class APIParse:
    data_of_vacancies: VacancyStorage = {}
    vacancies: list[dict] = []

    API_URL: str = "https://api.hh.ru/vacancies"
    DEFAULT_PARAMS: dict[str, float | int | str] = {
        'area': 113,
        'per_page': 100,
        'industry': 7,
        'page': 0
    }
    """ all another params for search vacancy you can find on:
        1. https://api.hh.ru/openapi/redoc#tag/Poisk-vakansij
        2. https://api.hh.ru/dictionaries, but there not always correct info """
    DEFAULT_HEADER = {
                "user-agent": fake_useragent.UserAgent().random
            }
    
    logger: logging.Logger
    json_path: str
    def __init__(self, log_path: str, json_path: str) -> None:
        self.logger = setup_logger(file_path=log_path, log_name="API", file_name="scraper")
        self.json_path = json_path
        self.run()
    
    def run(self) -> None:
        self.pagination()
        self.sort_vacancies()
        self.save_data()
    
    def get_api(self) -> dict[str, Any]:
        """ parsing api hh.ru """
        try:
            response = httpx.get(self.API_URL, params=self.DEFAULT_PARAMS, headers=self.DEFAULT_HEADER)
            status: int = response.status_code
            if status != 200:
                self.logger.critical(f"bad connection: {status}")
                raise ValueError()
            return response.json()
        except httpx.RequestError as e:
            self.logger.critical(f"request error: {e}")
            raise RequestError()
        except Exception as e:
            self.logger.critical(f'connection error: {e}')
            raise Exception()
        
    def sort_api(self, api: dict[str, Any]) -> None:
        """ sort api json """
        vacancies: list[Any] = api.get('items', [])
        for vacancy in vacancies:
            self.vacancies.append(vacancy)
    
    def sort_vacancy(self, vacancy_json: dict[str, Any]) -> None:
        """ 
        parsing info form vacancy
        
        args:
            - vacancy_json: dicit with info about vacancy
        
        return: vacansy will be add in data
        """
        try:
            vacancy_id = vacancy_json.get('id')
            self.logger.debug(f"start parsing vacancy: {vacancy_id}")
            self.data_of_vacancies[vacancy_id] = {
                'overview': self.sort_vacancy_overview(vacancy_json),
                'details': self.sort_vacancy_details(vacancy_json)
            }
            self.logger.debug(f"successful parsing vacancy")
        except Exception as e:
            self.logger.warning(f'failed parsing vacancy: {e}')
        except TypeError as te:
            self.logger.warning(f'failed parsing vacancy: {te}')

    @staticmethod
    def sort_vacancy_overview(vacancy_json: dict) -> VacancyOverview:
        """ parsing info form vacancy
        
        args:
            - vacancy_json: dicit with info about vacancy
        
        return: vacansy will be add in data """
        try:
            salary_data = vacancy_json.get('salary_range', {})
            if salary_data is None:
                salary_data = {}

            published_at_str = vacancy_json.get('published_at')
            published_at = None
            if published_at_str:
                published_at = datetime.fromisoformat(published_at_str).strftime('%Y-%m-%d %H:%M:%S')
            
            overview_data: VacancyOverview = {
                'name': get_json_element(vacancy_json),
                'salary_from': salary_data.get('from'),
                'salary_to': salary_data.get('to'),
                'salary_currency': salary_data.get('currency'),
                'employer': get_json_element(vacancy_json.get('employer', {})),
                'area': get_json_element(vacancy_json.get('area', {})),
                'experience': get_json_element(vacancy_json.get('experience', {})),
                'schedule': get_json_element(vacancy_json.get('schedule', {})),
                'employment': get_json_element(vacancy_json.get('employment', {})),
                'published_at': published_at,
                'alternate_url': vacancy_json.get('alternate_url'),
                'archived': vacancy_json.get('archived', False)
            }
            return overview_data
        except Exception as e:
            raise Exception(f"overview - {e}")

    @staticmethod
    def sort_vacancy_details(vacancy_json: dict[str, Any]) -> VacancyDetails:
        """ parsing vacancy_json to datails format """
        try:
            salary_data = vacancy_json.get('salary_range', {})
            if salary_data is None:
                salary_data = {}
            salary_mode = get_json_element(salary_data.get('mode', {}))
            salary_frequency = get_json_element(salary_data.get('frequency', {}))

            snippet = vacancy_json.get('snippet', {})
            requirement = snippet.get('requirement')
            responsibility = snippet.get('responsibility')

            details_data = {
                'salary_mode': salary_mode,
                'salary_frequency':salary_frequency,
                'requirement': requirement,
                'responsibility': responsibility
            }
            list_of_dict: list[str] = ['working_hours', 'working_hours','work_schedule_by_days','professional_roles']
            for dictionary_name in list_of_dict:
                dictionary: dict[str, str] = vacancy_json.get(dictionary_name, [])
                if dictionary is None:
                    continue
                for element in dictionary:
                    details_data[dictionary_name] = {
                        element.get('id'): element.get('name')
                    }
            return details_data
        except Exception as e:
            raise Exception(f"details - {e}")

    def pagination(self) -> None:
        """ parsing of all api pages. Well, almost, official api limit is 20 pages for 100 vacancies. """
        api: dict[str, Any] = self.get_api()
        pages: int = api.get('pages')
        current_page: int = api.get('page')
        for page in range(pages):
            self.DEFAULT_PARAMS['page'] = page
            self.sort_api(self.get_api())
            self.logger.info(f"parsing api page: {page} ")
    
    def sort_vacancies(self) -> None:
        """ sort all vacancies """
        for vacancy in self.vacancies:
            self.sort_vacancy(vacancy)
    
    def save_data(self) -> None:
        """ saving vacancies in json data"""
        try:
            with open(self.json_path, 'w', encoding='utf-8') as file:
                json.dump(self.data_of_vacancies, file, indent=4, ensure_ascii=False)
                self.logger.info("vacancies was save in json data")
        except json.JSONDecodeError as e:
            self.logger.critical(f'error in saving vacancies: {e}')
            raise json.JSONDecodeError()    
