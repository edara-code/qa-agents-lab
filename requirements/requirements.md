# Home Speaker weather skill: requirements

The weather skill answers weather questions for a smart speaker. It gets weather data from Open-Meteo (https://open-meteo.com), a public weather service.

| ID | Requirement |
|---|---|
| R01 | A city name is resolved to a place. If no place matches, the skill returns HTTP 404 with `{"error": "I couldn't find that place."}`. An empty city also returns this error. |
| R02 | A city may include a qualifier after a comma: a US state abbreviation (`Dublin, CA`), a country code (`Dublin, IE`) or a country name (`Dublin, Ireland`). US state abbreviations are checked first, so `Dublin, CA` means Dublin, California. Only places that match the qualifier are used; if none match, R01 applies. Without a qualifier, the first search result is used. |
| R03 | Temperatures are in Celsius by default. With `units=fahrenheit`, they are converted with F = C × 9/5 + 32. All temperatures are rounded to the nearest whole degree, with halves rounded up (15.5 → 16). Any other units value returns HTTP 400 with `{"error": "Units must be celsius or fahrenheit."}`. |
| R04 | Days are counted in the city's local time zone. "today" is the current date where the city is, "tomorrow" is the next date there, and a number N means N days after today there. |
| R05 | An umbrella is needed if the day's maximum chance of rain is 40% or more, or the day's expected rain is 1.0 mm or more. |
| R06 | Forecasts are available for today and the next 6 days (day 0 to 6). A day number from 7 upward returns HTTP 400 with `{"error": "I can only forecast up to 7 days ahead."}`. Any other day value (for example `yesterday` or `-1`) returns HTTP 400 with `{"error": "Day must be today, tomorrow, or a number of days ahead from 0 to 6."}`. |
| R07 | Weather codes are described in words: 0 Clear; 1, 2 Partly cloudy; 3 Cloudy; 45, 48 Fog; 51, 53, 55 Drizzle; 61, 63, 65 Rain; 71, 73, 75 Snow; 80, 81, 82 Rain showers; 95, 96, 99 Thunderstorm; any other code Unknown. |
| R08 | If the weather service times out, returns an error, or sends unusable data, the skill returns HTTP 503 with `{"error": "Weather is unavailable right now."}`. It never makes up weather. |
| R09 | Every successful weather answer includes `"source": "Open-Meteo (CC BY 4.0)"`. |
