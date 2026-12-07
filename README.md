# keraladaily

free json api for kerala data. weather, prayer times, inr rates, gold rate.
it rebuilds itself every 6 hours using github actions.

**live:** https://keralafortune.denelli.in/

base url `https://keralafortune.denelli.in`

```
/api/v1/weather/kerala.json       all 14 districts, 3 day forecast
/api/v1/prayer-times/kerala.json  8 towns
/api/v1/currency/inr.json         22 currencies
/api/v1/metals/india.json         gold + silver, akgsma kerala rate
/api/v1/news/kerala.json         latest 20 kerala headlines (the hindu rss)
/api/v1/index.json                manifest, shows if anything went stale
```

no key, no signup, cors is open so you can call it from anywhere.

```js
const res = await fetch('https://keralafortune.denelli.in/api/v1/weather/kerala.json');
const { data } = await res.json();
```

data comes from open-meteo, aladhan, open.er-api.com, akgsma.com (kerala gold rate) and the hindu's kerala rss feed (headlines and links only, credit goes to them). all free.
if one of them goes down, the last good data stays live and the manifest marks it stale.
