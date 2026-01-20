import httpx
import logging
import fake_useragent
from datetime import datetime
from typing import Any, TypedDict, Optional
from config import setup_logger


class APIParse:
    data_of_vacancies_overview: list[Any] = []
    data_of_vacancies_details: list[Any] = []
    vacancies: list[dict[str, Any]] = []

    API_URL: str = "https://api.hh.ru/vacancies"
    DEFAULT_PARAMS: dict[str, float | int | str] = {
        'area': 113,
        'per_page': 100,
        'industry': 7,
        'page': 0
    }
    """
        all another params for search vacancy you can find on:
        1. https://api.hh.ru/openapi/redoc#tag/Poisk-vakansij
        2. https://api.hh.ru/dictionaries, but there not always correct info
    """
    DEFAULT_HEADER = {
                "user-agent": fake_useragent.UserAgent().random
            }
    
    logger: logging.Logger

    def __init__(self, log_path: str) -> None:
        self.logger = setup_logger(file_path=log_path, log_name="API", file_name="scraper")
        self.pagination()
        self.sort_vacancies()
    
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
            self.data_of_vacancies_overview.append(self.sort_vacancy_overview(vacancy_json))
            self.data_of_vacancies_details.append(self.sort_vacancy_details(vacancy_json))
            self.logger.debug(f"successful parsing vacancy")
        except Exception as e:
            self.logger.warning(f'failed parsing vacancy: {e}')
        except TypeError as te:
            self.logger.warning(f'failed parsing vacancy: {te}')
    
    @staticmethod
    def sort_vacancy_overview(vacancy_json: dict[str, Any]) -> list[Any]:
        """
        parsing vacancy_json to overview format
        """
        try:
            salary_data = vacancy_json.get('salary_range', {})
            if salary_data is None:
                salary_data = {}
            salary_from = salary_data.get('from')
            salary_to = salary_data.get('to')
            salary_currency = salary_data.get('currency')

            published_at_str = vacancy_json.get('published_at')
            published_at = None
            if published_at_str:
                published_at = datetime.fromisoformat(published_at_str).strftime('%Y-%m-%d %H:%M:%S')
            
            overview_data = (
                vacancy_json.get('id'),
                APIParse.get_json_element(vacancy_json),
                salary_from,
                salary_to,
                salary_currency,
                APIParse.get_json_element(vacancy_json.get('employer', {})),
                APIParse.get_json_element(vacancy_json.get('area', {})),
                APIParse.get_json_element(vacancy_json.get('experience', {})),
                APIParse.get_json_element(vacancy_json.get('schedule', {})),
                APIParse.get_json_element(vacancy_json.get('employment', {})),
                published_at,
                vacancy_json.get('alternate_url'),
                vacancy_json.get('archived', False)
            )
            return overview_data
        except Exception as e:
            raise Exception(f"overview - {e}")

    @staticmethod
    def sort_vacancy_details(vacancy_json: dict[str, Any]) -> list[Any]:
        """
            parsing vacancy_json to datails format
        """
        try:
            salary_data = vacancy_json.get('salary_range', {})
            if salary_data is None:
                salary_data = {}
            salary_mode = APIParse.get_json_element(salary_data.get('mode', {}))
            salary_frequency = APIParse.get_json_element(salary_data.get('frequency', {}))

            snippet = vacancy_json.get('snippet', {})
            requirement = snippet.get('requirement')
            responsibility = snippet.get('responsibility')

            work_formats_dict: list[dict[str, Any]] = vacancy_json.get('work_format', [])
            work_formats: list[Any] = [APIParse.get_json_element(work_format) for work_format in work_formats_dict]

            working_hours_dict: list[dict[str, Any]] = vacancy_json.get('working_hours', [])
            working_hours: list[Any] = [APIParse.get_json_element(wh) for wh in working_hours_dict]

            work_schedule_by_days_dict: list[dict[str, Any]] = vacancy_json.get('work_schedule_by_days', [])
            work_schedule_by_days: list[Any] = [APIParse.get_json_element(wsbd) for wsbd in work_schedule_by_days_dict]

            professional_roles_dict: list[dict[str, Any]] = vacancy_json.get('professional_roles', {})
            professional_roles: list[Any] = [APIParse.get_json_element(pr) for pr in professional_roles_dict]

            details_data = (
                vacancy_json.get('id'),
                salary_mode,
                salary_frequency,
                requirement,
                responsibility,
                work_formats,
                working_hours,
                work_schedule_by_days,
                professional_roles
            )
            return details_data
        except Exception as e:
            raise Exception(f"details - {e}")
    
    @staticmethod
    def get_json_element(directory: dict, element_name: str = "name") -> str:
        """ safe getting name from directory """
        default_name: str = "None"
        try:
            return directory.get(element_name).replace('\xa0', ' ')
        except:
            return default_name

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

    
    


