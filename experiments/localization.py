"""Add localization to the shipped dashboard without changing older proposals."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
LANGUAGES = {'en': 'English', 'ja': '日本語', 'es': 'Español', 'de': 'Deutsch',
             'pt': 'Português', 'fr': 'Français', 'uk': 'Українська'}


def catalog():
    result = {language: {} for language in LANGUAGES if language != 'en'}
    for number, row in enumerate((HERE / 'translations.tsv').read_text(encoding='utf-8').splitlines(), 1):
        if not row or row.startswith('#'):
            continue
        source, *translations = row.split('\t')
        if len(translations) != len(result) or not all(translations) or source in result['ja']:
            raise ValueError(f'Invalid translation row {number}: {source}')
        placeholders = set(re.findall(r'\{(\w+)\}', source))
        for language, translation in zip(result, translations):
            if set(re.findall(r'\{(\w+)\}', translation)) != placeholders:
                raise ValueError(f'Mismatched placeholders in {language} on translation row {number}')
            result[language][source] = translation
    return result


def script():
    source = (HERE / 'localization.js').read_text(encoding='utf-8')
    return source.replace('/* @CATALOG@ */', json.dumps(catalog(), ensure_ascii=False))


def settings():
    options = ''.join(f'<option value="{code}" lang="{code}">{name}</option>' for code, name in LANGUAGES.items())
    return ('<label for="language">Language</label><select id="language">'
            '<option value="system">Browser default</option>' + options + '</select>')


def dashboard(js, change):
    js = change(js, "    const $ = (id) => document.getElementById(id);", """    const $ = (id) => document.getElementById(id);
    const { language = 'en', locale = 'en-GB', t = (message, values) =>
      values ? message.replace(/\\{(\\w+)\\}/g, (_, name) => values[name] ?? '') : message } = window.HomeLanguage || {};
    const localizedTime = (date, zone) => formatter(zone, {hour: 'numeric', minute: '2-digit'}, locale).format(date);
    const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 0, useGrouping: false });
    const percent = new Intl.NumberFormat(locale, { style: 'percent' });
    function placeName(place) {
      if (!place) return '';
      if (place.gps && place.name.startsWith('Near ')) return t('Near {city}', {city: t(place.name.slice(5))});
      return place.label ? place.name : t(place.name);
    }""")
    js = change(js, 'function formatter(zone, options) {\n      const key = JSON.stringify([zone, options]);',
                "function formatter(zone, options, language = 'en-GB') {\n      const key = JSON.stringify([zone, options, language]);")
    js = change(js, "new Intl.DateTimeFormat('en-GB', { ...options, timeZone: zone })",
                'new Intl.DateTimeFormat(language, { ...options, timeZone: zone })')
    js = change(js, 'const time = (instant, zone) => clockText(parts(instant, zone, timeOptions));',
                "const time = (instant, zone) => language === 'en' ? clockText(parts(instant, zone, timeOptions)) : localizedTime(instant, zone);")
    js = change(js, "      const [clock, period] = value.split(' ');", "      const [clock, period] = language === 'en' ? value.split(' ') : [value];")
    js = change(js, "write($('place-name'), view?.name || 'Set location');", "write($('place-name'), placeName(view) || t('Set location'));")
    js = change(js, 'const label = view?.label || view?.name;', 'const label = view?.label || placeName(view);')
    js = change(js, "label ? `Change weather location: ${label}` : 'Set weather location'", "label ? t('Change weather location: {city}', {city: label}) : t('Set weather location')")
    js = change(js, "write($('weather-condition'), description);", "write($('weather-condition'), t(description));")
    js = change(js, "String(Math.round(\n", "number.format(Math.round(\n")
    js = change(js, "language: 'en', format: 'json'", "language, format: 'json'")
    for old, new in {
        '`Add ${label}`': "t('Add {city}', {city: label})",
        '`${label} is already in your city clocks.`': "t('{city} is already in your city clocks.', {city: label})",
        '`Remove ${name}`': "t('Remove {city}', {city: name})",
        'return first.name === second.name &&': 'return (first.lat === second.lat && first.lon === second.lon) ||\n        first.name === second.name &&',
        'city.label || city.name;\n        const remove': 'city.label || placeName(city);\n        const remove',
        "html('span', 'clock-city', city.name)": "html('span', 'clock-city', placeName(city))",
        "`${hours ? `${hours}h ` : ''}${minutes}m to sunrise`": "t('{duration} to sunrise', {duration: hours ? t('{hours}h {minutes}m', {hours, minutes}) : t('{minutes}m', {minutes})})",
        "write($('moon-phase'), phase);": "write($('moon-phase'), t(phase));",
        "`${Math.round(100 * fraction)}%`": 'percent.format(fraction)',
        "paintTime(clock.clockTime, clockText(cityTime));": "paintTime(clock.clockTime, language === 'en' ? clockText(cityTime) : localizedTime(now, clock.city.zone));",
        "write($('weekday'), local.weekday);": "write($('weekday'), formatter(zone, {weekday: 'long'}, locale).format(now));",
        "paintTime($('local-time'), clockText(local));": "paintTime($('local-time'), language === 'en' ? clockText(local) : localizedTime(now, zone));",
        "write($('local-zone'), local.timeZoneName);": "write($('local-zone'), language === 'en' ? local.timeZoneName : formatter(zone, { timeZoneName: 'short', hour: 'numeric' }, locale).formatToParts(now).find(part => part.type === 'timeZoneName').value);",
    }.items():
        js = change(js, old, new)
    js = change(js, "      write($('day'), local.day);\n      write($('month'), local.month);", """      if (language === 'en') {
        write($('day'), local.day);
        write($('month'), local.month);
      } else {
        const date = formatter(zone, {month: 'long', day: 'numeric'}, locale).formatToParts(now);
        const day = $('day');
        const month = $('month');
        const headline = day.parentElement;
        const value = date.map(part => part.value).join('');
        if (headline.dataset.date !== value) {
          headline.dataset.date = value;
          headline.replaceChildren(...date.map(({type, value}) => {
            const node = type === 'day' ? day : type === 'month' ? month : document.createTextNode(value);
            if (type !== 'literal') write(node, value);
            return node;
          }));
        }
      }""")
    for message in (
        'Location not set', 'degrees Fahrenheit', 'degrees Celsius', 'Loading weather…',
        'Weather unavailable', 'Add city clock', 'Location', 'Close city clock search',
        'Close location selector', 'Finding your location…', 'Location permission denied. Search for a city.',
        'Location unavailable. Search for a city.', 'Enter at least two characters.', 'Searching…',
        'No cities found.', 'City search unavailable. Try again.', 'No complete solar cycle nearby', 'Remove',
    ):
        js = change(js, repr(message), f't({message!r})')
    return js
