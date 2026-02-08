import pytest
import json
import core.APIparser as APIP
from typing import Any
from config import Project
from core.filter import Filter

pj = Project()
paths = pj.get_str_paths()
with open(paths.get('testdata'), 'r', encoding='utf-8') as file:
    testdata = json.load(file)
vacancies: list[dict] = testdata.get('vacancies')
filters: list[dict] = testdata.get('filters')

def test_sort_vacancies_overview() -> None:
    """ test for function sort_vacancy_overview from class APIparse """
    for vacancy in vacancies:
        overview: APIP.VacancyOverview = APIP.APIParse.sort_vacancy_overview(vacancy)
        salary = vacancy.get('salary_range',  {})
        if salary is None: 
            salary = {}

        assert overview.get('name') == vacancy.get('name')
        assert salary.get('salary_from') == vacancy.get('salary_from')
        assert salary.get('salary_to') == vacancy.get('salary_to')
        assert salary.get('salary_currency') == vacancy.get('salary_currency')
        assert APIP.get_json_element(vacancy.get('employer')) == str(overview.get('employer'))
        assert APIP.get_json_element(vacancy.get('area')) == str(overview.get('area'))
        assert APIP.get_json_element(vacancy.get('experience')) == str(overview.get('experience'))
        assert APIP.get_json_element(vacancy.get('schedule')) == str(overview.get('schedule'))
        assert APIP.get_json_element(vacancy.get('employment')) == str(overview.get('employment'))
        assert overview.get('alternate_url') == vacancy.get('alternate_url')
        assert overview.get('archived') == vacancy.get('archived')

def test_sort_vacancies_details() -> None:
    """ test for function sort_vacancy_details from class APIparse """
    for vacancy in vacancies:
        details: APIP.VacancyDetails = APIP.APIParse.sort_vacancy_details(vacancy)
        salary = vacancy.get('salary_range',  {})
        if salary is None: 
            salary = {}
        snippet = vacancy.get('snippet', {})
        requirement = snippet.get('requirement')
        responsibility = snippet.get('responsibility')

        assert salary.get('salary_mode') == vacancy.get('salary_mode')
        assert salary.get('salary_frequency') == vacancy.get('salary_frequency')
        if requirement is not None:
            assert requirement[:20] == details.get('requirement')[:20]
        else:
            assert None == details.get('requirement')
        if responsibility is not None:
            assert responsibility[:20] == details.get('responsibility')[:20]
        else:
            assert None == details.get('responsibility')

filt = Filter(paths.get('database'), paths.get('logs'), paths.get('tmpdb'), paths.get('overview'), paths.get('details'))

def test_get_merge_dataframe() -> None:
    assert filt.get_merge_dataframe() is not None

def test_apply_filters() -> None:
    df = filt.get_merge_dataframe()
    for filter in filters:
        filtered_df = filt.apply_filters(df, filter)
        assert len(filtered_df) <= len(df)