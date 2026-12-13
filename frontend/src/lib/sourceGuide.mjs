
const copy = {
  en: {
    clarify: 'Do you mean a passport application or a driving licence?',
    abstain: 'I can’t verify that from the reviewed sources. This guide covers basic application preparation only, not individual fees, status, approval, or timelines.',
    stale: 'These instructions are due for a source review. No guidance is shown until the source is checked again.',
    passport: 'Choose first issue or re-issue on Passport Seva, then use its official Document Advisor to check the documents for your case.',
    driving: 'Start on Sarathi by selecting your state or union territory. Choose learner, new licence, or renewal to see the official instructions for that selection.',
  },
  hi: {
    clarify: 'आप पासपोर्ट आवेदन के बारे में पूछ रहे हैं या ड्राइविंग लाइसेंस के बारे में?',
    abstain: 'जाँचे गए स्रोतों से इसकी पुष्टि नहीं कर सकते। यह गाइड केवल आवेदन की तैयारी के लिए है, व्यक्तिगत शुल्क, स्थिति, मंज़ूरी या समय-सीमा के लिए नहीं।',
    stale: 'स्रोत की दोबारा जाँच होनी है। तब तक निर्देश नहीं दिखाए जाएँगे।',
    passport: 'Passport Seva पर पहला पासपोर्ट या दोबारा जारी कराने का विकल्प चुनें। अपने दस्तावेज़ों की पुष्टि आधिकारिक Document Advisor से करें।',
    driving: 'Sarathi पर अपना राज्य या केंद्रशासित प्रदेश चुनें। फिर लर्नर, नया लाइसेंस या नवीनीकरण का विकल्प चुनकर उसके आधिकारिक निर्देश देखें।',
  },
  ta: {
    clarify: 'கடவுச்சீட்டு விண்ணப்பமா அல்லது ஓட்டுநர் உரிமமா?',
    abstain: 'சரிபார்த்த மூலங்களிலிருந்து இதை உறுதிப்படுத்த முடியவில்லை. இது விண்ணப்பத் தயாரிப்புக்கு மட்டுமே; தனிப்பட்ட கட்டணம், நிலை, ஒப்புதல் அல்லது காலக்கெடுவைத் தெரிவிக்காது.',
    stale: 'இந்த மூலத்தை மீண்டும் சரிபார்க்க வேண்டும். அதுவரை வழிமுறைகள் காட்டப்படாது.',
    passport: 'Passport Seva தளத்தில் புதிய கடவுச்சீட்டு அல்லது மறுவழங்கலைத் தேர்ந்தெடுக்கவும். தேவையான ஆவணங்களை அதிகாரப்பூர்வ Document Advisor மூலம் உறுதிசெய்யவும்.',
    driving: 'Sarathi தளத்தில் உங்கள் மாநிலம் அல்லது ஒன்றியப் பிரதேசத்தைத் தேர்ந்தெடுக்கவும். பழகுநர் உரிமம், புதிய உரிமம் அல்லது புதுப்பித்தலுக்கான வழிமுறைகளை அங்கே பார்க்கவும்.',
  },
};
const labels = {
  passport: ['passport application', 'ordinary passport', 'passport', 'पासपोर्ट आवेदन', 'पासपोर्ट', 'கடவுச்சீட்டு விண்ணப்பம்', 'கடவுச்சீட்டுக்கு', 'கடவுச்சீட்டு'],
  driving: ['driving licence ड्राइविंग लाइसेंस', 'driving licence', 'driving license', 'driver licence', 'driver license', 'ड्राइविंग लाइसेंस', 'चालक लाइसेंस', 'ஓட்டுநர் உரிமம்', 'ஓட்டுநர் உரிமத்திற்கு'],
};
const prep = {
  en: /^(?:|application|apply|documents|renewal|checklist|how (?:do|can) i (?:apply for|get|renew)(?: (?:a|my|the))?|what documents (?:do i need|required)(?: for(?: (?:a|my|the))?)?|how to (?:apply for|get|renew)(?: a)?|documents needed for(?: a)?)$/u,
  hi: /^(?:|आवेदन|दस्तावेज़|दस्तावेज|कैसे बनवाएँ|कैसे बनवाएं|के लिए आवेदन कैसे करें|के लिए कौन से दस्तावेज़ चाहिए|के लिए कौन से दस्तावेज चाहिए|नवीनीकरण)$/u,
  ta: /^(?:|விண்ணப்பம்|ஆவணங்கள்|எப்படி பெறுவது|என்ன ஆவணங்கள் தேவை|புதுப்பித்தல்)$/u,
};
const generic = {
  en: /^(?:what documents do i need|which documents are required|how do i apply|what documents are required|how do i choose my state)$/u,
  hi: /^(?:कौन से दस्तावेज़ चाहिए|कौन से दस्तावेज चाहिए|आवेदन कैसे करें|राज्य कैसे चुनें)$/u,
  ta: /^(?:என்ன ஆவணங்கள் தேவை|எப்படி விண்ணப்பிப்பது|மாநிலத்தை எப்படி தேர்ந்தெடுப்பது)$/u,
};
const normalize = text => text.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim();

export function guide(sources, question, language, now = new Date()) {
  const lang = Object.prototype.hasOwnProperty.call(copy, language) ? language : 'en';
  const say = copy[lang];
  const fail = kind => ({kind, service:null, url:null, text:say[kind]});
  if (typeof question !== 'string' || question.length > 300) return fail('abstain');
  const query = normalize(question);
  if (!query) return fail('abstain');
  const padded = ` ${query} `;
  const matches = Object.entries(labels).flatMap(([id, names]) => {
    const name = names.find(label => padded.includes(` ${label} `));
    return name ? [[id, name]] : [];
  });
  if (matches.length === 2) {
    const connector = matches.reduce((s, [, name]) => s.replace(` ${name} `, ' '), padded).trim();
    return /^(?:|or|and|या|और|அல்லது|மற்றும்)$/u.test(connector) ? fail('clarify') : fail('abstain');
  }
  if (!matches.length) return fail(generic[lang].test(query) ? 'clarify' : 'abstain');
  const [service, name] = matches[0];
  const rest = padded.replace(` ${name} `, ' ').trim();
  if (!prep[lang].test(rest)) return fail('abstain');
  const age = (Math.floor(Number(now) / 86400000) * 86400000 - Date.parse(sources.checked)) / 86400000;
  if (!(age >= 0 && age <= sources.maxAgeDays)) return fail('stale');
  const source = sources.services[service];
  return {kind:'answer', service, url:source.url, sourceTitle:source.title, checked:sources.checked, text:say[service]};
}
