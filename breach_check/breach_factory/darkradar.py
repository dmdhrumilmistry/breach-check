"""
This module contains the implementation of DarkRadar class which checks emails against infostealer logs using
Dark Radar's free API (no API key). Docs: https://darkradar.com/docs/free-api
"""
from json import loads as json_loads
from breach_check.breach_factory.base import BaseBreachBackend
from breach_check.logger import logger
from breach_check.http import AsyncRequests
from breach_check.breach_factory.base import ResultSchema


class DarkRadar(BaseBreachBackend):
    """
    Checks email for info stealer breaches using Dark Radar's free API.
    """

    def __init__(self, http_client: AsyncRequests, *args, **kwargs) -> None:
        super().__init__(http_client, *args, **kwargs)
        # free tier: daily limit per IP address
        self._api_url = 'https://api.darkradar.com/api/data'

    async def check_email_breaches(self, email: str) -> dict:
        res_data = {
            'email': email,
            'breaches': [],
            'fields': [],
            'total': None
        }

        payload = {
            'searchType': 'email',
            'searchValue': email,
        }
        response = await self._http_client.request(
            url=self._api_url,
            method='GET',
            params=payload
        )

        status_code = response.get('status')

        match status_code:
            case 200:
                data = json_loads(response.get('res_body', '{}')).get('data') or {}
                if not data.get('found'):
                    logger.info('No breaches found for %s', email)
                    res_data['total'] = 0
                    return res_data

                logger.warning('Breaches found for %s', email)
                breach = (
                    f'infostealer: {data.get("stealerFamily") or "unknown family"}, '
                    f'last seen {data.get("lastSeen") or "unknown"}, '
                    f'saved logins {data.get("services") or "unknown"}'
                )
                res_data['breaches'] = [data]
                res_data['total'] = 1

                self.result_schemas.append(ResultSchema(
                    email=email,
                    breaches=[breach],
                    total=1
                ))

            case 429:
                logger.warning('Rate Limited (Dark Radar daily free limit)')

            case _:
                logger.error('Failed with status code: %s', str(status_code))
                logger.error('Response: %s\nResponse Body: %s', str(response), str(response.get("res_body", {})))

        return res_data
