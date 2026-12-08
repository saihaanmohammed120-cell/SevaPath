const data = require('./reviewed-data.json');

const languages = { en: 0, hi: 1, ta: 2 };
const detail = new RegExp(data.DETAIL, 'iu');
const noMatch = {
  en: 'This preview covers Passport Application and Driving Licence only. Which of those do you need?',
  hi: 'यह पूर्वावलोकन केवल पासपोर्ट आवेदन और ड्राइविंग लाइसेंस के लिए है। आपको इनमें से कौन-सी सेवा चाहिए?',
  ta: 'இந்த முன்னோட்டம் கடவுச்சீட்டு விண்ணப்பம் மற்றும் ஓட்டுநர் உரிமத்திற்கானது மட்டுமே. எது தேவை?',
};

function passClarification(q, lang) {
  const has = (...terms) => terms.some((s) => q.includes(s));
  const parts = [];
  if (has('upload', 'अपलोड', 'பதிவேற்ற') && has('authenticat', 'verif', 'प्रमाणित', 'सत्याप', 'சரிபார்க்க', 'அங்கீகார')) {
    parts.push(data._PASSPORT_CLARIFICATIONS.upload[lang]);
  }
  if (has('guarant', 'गारंटी', 'உத்தரவாத', 'உறுதி') &&
      has('approv', 'मंज़ूरी', 'मंजूरी', 'स्वीकृति', 'अनुमोदन', 'அனுமதி', 'ஒப்புதல்')) {
    parts.push(data._PASSPORT_CLARIFICATIONS.approval[lang]);
  }
  return parts.length ? [...parts, data._PASSPORT_STATUS[lang]].join(' ') : '';
}

function guide(question, requestedLanguage, now = new Date()) {
  const wanted = typeof requestedLanguage === 'string' ? requestedLanguage.toLowerCase() : '';
  const lang = Object.hasOwn(languages, wanted) ? wanted : 'en';
  const idx = languages[lang];
  const query = ` ${question.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim()} `;
  const matches = Object.entries(data._LABELS)
    .filter(([, labels]) => labels.some((label) => query.includes(` ${label} `))).map(([id]) => id);
  const base = { provider_used: 'deterministic', model_used: 'official_source_pilot',
    official_sources: [], suggested_actions: [], retrieved_services: [],
    safety_notice: 'SevaPath is a guide, not a government authority.' };
  if (!matches.length) return { ...base, reason: 'pilot_out_of_scope', reply: noMatch[lang] };
  if (matches.length !== 1) return { ...base, reason: 'pilot_choose_service', reply: data._COPY.pilot_choose_service[idx] };
  const day = Date.parse(now.toISOString().slice(0, 10));
  const age = (day - Date.parse(data.CHECKED)) / 86400000;
  if (age < 0 || age > data.MAX_AGE_DAYS) {
    return { ...base, reason: 'pilot_source_needs_review', reply: data._COPY.pilot_source_needs_review[idx] };
  }
  const id = matches[0];
  const title = data._TITLES[id][lang];
  const [sourceTitle, url] = data._SOURCES[id];
  const passport = id === data.PASSPORT;
  const chapter = `${passport ? 'passport' : 'driving'}_${detail.test(question) ? 'detail' : 'start'}`;
  const clarification = passport ? passClarification(question.toLowerCase(), lang) : '';
  return { ...base,
    reason: clarification ? 'passport_clarification' : (passport && question.trim().toLowerCase() === 'passport application' ? 'exact_match' : `pilot_${chapter}`),
    reply: clarification || `${title}\n\n${data._COPY[chapter][idx]}`,
    official_sources: [{ title: sourceTitle, url, checked_on: data.CHECKED, service_id: id }],
    suggested_actions: [{ type: 'open_service', label: title, service_id: id, is_test_fixture: false }],
  };
}
module.exports = { guide };
