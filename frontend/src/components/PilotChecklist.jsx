import React, { useState } from 'react';
import sources from '../lib/pilot-checklist-sources.json';

const STORAGE_KEY = 'sevapath-pilot-checklist-v1';
const DAY_MS = 86400000;
const COPY = {
  en: {
    title: 'Preparation checklist', service: 'Service',
    local: 'Only checklist ticks are saved in this browser. Do not enter personal details here.',
    unsaved: 'Browser storage is unavailable. Your ticks will not be saved.',
    clear: 'Clear this checklist', checked: 'Source checked',
    stale: 'This source is due for review. Check the official site before taking action.',
    passport: [
      'Identify whether this is a first ordinary passport or a re-issue.',
      'Find the instructions for that application type on Passport Seva.',
      'Use the official Document Advisor to confirm which documents apply to you.',
    ],
    driving: [
      'Open Sarathi and select the state or union territory where you need the service.',
      'Select the licence service you need, such as learner, new licence, or renewal.',
      'Check the instructions, documents and fees on the portal for that selection.',
    ],
  },
  hi: {
    title: 'तैयारी की सूची', service: 'सेवा',
    local: 'केवल सूची के टिक इस ब्राउज़र में सहेजे जाते हैं। यहाँ निजी जानकारी न दें।',
    unsaved: 'ब्राउज़र में सहेजने की सुविधा उपलब्ध नहीं है। आपके टिक सहेजे नहीं जाएँगे।',
    clear: 'इस सूची के टिक हटाएँ', checked: 'स्रोत की जाँच',
    stale: 'इस स्रोत की फिर से जाँच होनी है। आगे बढ़ने से पहले आधिकारिक साइट देखें।',
    passport: [
      'तय करें कि यह पहला साधारण पासपोर्ट है या दोबारा जारी कराने का आवेदन।',
      'उस आवेदन के निर्देश Passport Seva पर देखें।',
      'अपने ज़रूरी दस्तावेज़ों की पुष्टि आधिकारिक Document Advisor से करें।',
    ],
    driving: [
      'Sarathi खोलें और वह राज्य या केंद्रशासित प्रदेश चुनें जहाँ सेवा चाहिए।',
      'अपनी सेवा चुनें, जैसे लर्नर लाइसेंस, नया लाइसेंस या नवीनीकरण।',
      'अपने चुनाव के लिए लागू निर्देश, दस्तावेज़ और शुल्क पोर्टल पर देखें।',
    ],
  },
  ta: {
    title: 'தயாரிப்புப் பட்டியல்', service: 'சேவை',
    local: 'பட்டியலில் குறித்தவை மட்டும் இந்த உலாவியில் சேமிக்கப்படும். தனிப்பட்ட தகவல்களை இங்கே உள்ளிட வேண்டாம்.',
    unsaved: 'உலாவியில் சேமிக்க முடியவில்லை. நீங்கள் குறித்தவை சேமிக்கப்படாது.',
    clear: 'இந்தப் பட்டியலின் குறிகளை நீக்கு', checked: 'மூலம் சரிபார்த்த தேதி',
    stale: 'இந்த மூலத்தை மீண்டும் சரிபார்க்க வேண்டும். தொடரும் முன் அதிகாரப்பூர்வ தளத்தைப் பாருங்கள்.',
    passport: [
      'முதல் சாதாரண கடவுச்சீட்டா அல்லது மீண்டும் வழங்குவதற்கான விண்ணப்பமா என்று தீர்மானியுங்கள்.',
      'அந்த விண்ணப்ப வகைக்கான வழிமுறைகளை Passport Seva தளத்தில் பாருங்கள்.',
      'உங்களுக்குத் தேவையான ஆவணங்களை அதிகாரப்பூர்வ Document Advisor மூலம் உறுதிசெய்யுங்கள்.',
    ],
    driving: [
      'Sarathi தளத்தில் சேவை தேவைப்படும் மாநிலம் அல்லது ஒன்றியப் பிரதேசத்தைத் தேர்ந்தெடுங்கள்.',
      'பழகுநர் உரிமம், புதிய உரிமம் அல்லது புதுப்பித்தல் போன்ற தேவையான சேவையைத் தேர்ந்தெடுங்கள்.',
      'உங்கள் தேர்வுக்கான வழிமுறைகள், ஆவணங்கள் மற்றும் கட்டணத்தைத் தளத்தில் பாருங்கள்.',
    ],
  },
};
const SERVICES = ['passport', 'driving'];
const EMPTY = [false, false, false];
const normalizeTicks = (value) => EMPTY.map((_, index) => Array.isArray(value) && value[index] === true);

export function checklistSourceIsCurrent(checked, maxAgeDays, now = new Date()) {
  const age = (Date.parse(now.toISOString().slice(0, 10)) - Date.parse(checked)) / DAY_MS;
  return age >= 0 && age <= maxAgeDays;
}

function readTicks() {
  try {
    const value = JSON.parse(window.localStorage.getItem(STORAGE_KEY));
    if (value?.checked === sources.checked) {
      return Object.fromEntries(SERVICES.map((key) => [key, normalizeTicks(value[key])]));
    }
  } catch {
    // Corrupt or unavailable storage never prevents use of the checklist.
  }
  return {};
}

export default function PilotChecklist({ lang }) {
  const [service, setService] = useState('passport');
  const [allTicks, setAllTicks] = useState(readTicks);
  const [unsaved, setUnsaved] = useState(false);
  const language = Object.prototype.hasOwnProperty.call(COPY, lang) ? lang : 'en';
  const copy = COPY[language];
  const source = sources.services[service];
  const current = checklistSourceIsCurrent(sources.checked, sources.maxAgeDays);
  const ticks = allTicks[service] || EMPTY;

  function update(nextTicks) {
    const updated = { ...allTicks, [service]: nextTicks };
    setAllTicks(updated);
    try {
      if (SERVICES.some((key) => updated[key]?.some(Boolean))) {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...updated, checked: sources.checked }));
      } else {
        window.localStorage.removeItem(STORAGE_KEY);
      }
      setUnsaved(false);
    } catch {
      setUnsaved(true);
    }
  }

  return (
    <details className="min-w-0 rounded-lg border border-border bg-card px-3 text-sm">
      <summary data-testid="pilot-checklist-toggle" className="cursor-pointer py-3 font-semibold leading-relaxed [overflow-wrap:anywhere]">{copy.title}</summary>
      <div className="space-y-3 pb-3 leading-relaxed [overflow-wrap:anywhere]">
        <label className="block font-medium">
          {copy.service}
          <select data-testid="pilot-checklist-service" value={service} onChange={(e) => setService(e.target.value)}
            className="mt-1 block min-h-11 w-full rounded-md border border-border bg-background p-2 text-foreground">
            {SERVICES.map((key) => <option key={key} value={key}>{sources.services[key].titles[language]}</option>)}
          </select>
        </label>
        {current ? (
          <>
            <ul className="space-y-1">
              {copy[service].map((label, index) => (
                <li key={index}>
                  <label className="flex min-h-11 cursor-pointer items-start gap-2 rounded-md border border-border p-2">
                    <input data-testid={`pilot-checklist-step-${index}`} type="checkbox" checked={ticks[index]}
                      className="mt-1 h-4 w-4 shrink-0 accent-primary"
                      onChange={(e) => update(ticks.map((value, i) => i === index ? e.target.checked : value))} />
                    <span>{label}</span>
                  </label>
                </li>
              ))}
            </ul>
            <p className="text-xs">{copy.local}</p>
            <button type="button" data-testid="pilot-checklist-clear" onClick={() => update(EMPTY)}
              className="min-h-11 rounded-md border border-border px-3 py-1 text-sm font-medium hover:bg-muted">{copy.clear}</button>
            {unsaved && <p role="status" className="text-xs">{copy.unsaved}</p>}
          </>
        ) : <p role="status">{copy.stale}</p>}
        <div className="border-t border-border pt-2">
          <a data-testid="pilot-checklist-official-source" className="inline-flex min-h-11 items-center underline underline-offset-2"
            href={source.url} target="_blank" rel="noopener noreferrer">{source.title}</a>
          <p className="text-xs">{copy.checked}: <time data-testid="pilot-checklist-checked-on" dateTime={sources.checked}>{sources.checked}</time></p>
        </div>
      </div>
    </details>
  );
}
