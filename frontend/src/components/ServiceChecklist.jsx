import React, { useState } from 'react';
import sources from '../lib/service-checklist-sources.json';
import { ArrowUpRight, CarFront, ClipboardCheck, FileText } from 'lucide-react';

const STORAGE_KEY = 'sevapath-pilot-checklist-v1';
const DAY_MS = 86400000;
const COPY = {
  en: {
    title: 'Application checklists', service: 'Choose a service', jump: 'Browse application checklists',
    intro: 'Get ready for your application, then continue on the official portal.',
    progress: (done, total) => `${done} of ${total} steps checked`, portal: 'Open official portal',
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
    title: 'आवेदन की तैयारी की सूचियाँ', service: 'सेवा चुनें', jump: 'आवेदन की सूचियाँ देखें',
    intro: 'आवेदन की तैयारी करें, फिर आधिकारिक पोर्टल पर जाएँ।',
    progress: (done, total) => `${total} में से ${done} चरण पूरे`, portal: 'आधिकारिक पोर्टल खोलें',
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
    title: 'விண்ணப்பத் தயாரிப்புப் பட்டியல்கள்', service: 'சேவையைத் தேர்ந்தெடுக்கவும்', jump: 'விண்ணப்பப் பட்டியல்களைப் பார்க்கவும்',
    intro: 'விண்ணப்பத்திற்குத் தயாராகி, பிறகு அதிகாரப்பூர்வ தளத்தில் தொடருங்கள்.',
    progress: (done, total) => `${total} இல் ${done} படிகள் முடிந்தன`, portal: 'அதிகாரப்பூர்வ தளத்தைத் திறக்கவும்',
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

export const checklistCopy = (lang) => Object.prototype.hasOwnProperty.call(COPY, lang) ? COPY[lang] : COPY.en;

export default function ServiceChecklist({ lang }) {
  const [service, setService] = useState('passport');
  const [allTicks, setAllTicks] = useState(readTicks);
  const [unsaved, setUnsaved] = useState(false);
  const language = Object.prototype.hasOwnProperty.call(COPY, lang) ? lang : 'en';
  const copy = checklistCopy(lang);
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

  const done = ticks.filter(Boolean).length;

  return (
    <section id="application-checklists" tabIndex={-1} aria-labelledby="checklist-heading"
      className="mt-14 sm:mt-20 scroll-mt-24 min-w-0 rounded-2xl border border-border bg-card p-4 sm:p-7 shadow-sm [overflow-wrap:anywhere]">
      <header className="flex flex-wrap items-start gap-3">
        <span className="rounded-xl bg-primary/10 p-2.5 text-primary" aria-hidden="true"><ClipboardCheck size={22} /></span>
        <div className="min-w-0 flex-1">
          <h2 id="checklist-heading" className="text-xl sm:text-2xl leading-snug font-semibold">{copy.title}</h2>
          <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{copy.intro}</p>
        </div>
      </header>
      <fieldset className="mt-5 min-w-0">
        <legend className="mb-2 text-sm font-semibold">{copy.service}</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {SERVICES.map((key) => {
            const Icon = key === 'passport' ? FileText : CarFront;
            return (
              <label key={key} className="min-w-0">
                <input type="radio" name="checklist-service" value={key} checked={service === key}
                  onChange={() => setService(key)} className="peer sr-only" data-testid={`checklist-service-${key}`} />
                <span className="flex min-h-12 items-center gap-2 p-3 rounded-xl border border-border bg-background cursor-pointer font-semibold peer-checked:border-primary peer-checked:bg-primary/10 peer-focus-visible:ring-2 peer-focus-visible:ring-primary peer-focus-visible:ring-offset-2">
                  <Icon size={18} className="shrink-0 text-primary" aria-hidden="true" />{sources.services[key].titles[language]}
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>

      {current ? (
        <>
          <div className="mt-5 flex items-center gap-3">
            <progress className="min-w-0 w-full h-2 flex-1 accent-primary" value={done} max={ticks.length} aria-label={copy.progress(done, ticks.length)} />
            <span data-testid="checklist-progress" role="status" className="text-sm font-medium text-right max-w-[55%]">{copy.progress(done, ticks.length)}</span>
          </div>
          <ul className="mt-3 grid gap-2">
            {copy[service].map((label, index) => (
              <li key={index}>
                <label className="flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-border bg-background p-3 text-sm leading-relaxed">
                  <input data-testid={`checklist-step-${index}`} type="checkbox" checked={ticks[index]}
                    className="mt-0.5 h-5 w-5 shrink-0 accent-primary focus-visible:ring-2 focus-visible:ring-primary"
                    onChange={(e) => update(ticks.map((value, i) => i === index ? e.target.checked : value))} />
                  <span>{label}</span>
                </label>
              </li>
            ))}
          </ul>
          {unsaved && <p role="alert" className="mt-3 text-sm">{copy.unsaved}</p>}
        </>
      ) : <p role="status" className="mt-4 rounded-xl border border-border bg-muted p-3 text-sm">{copy.stale}</p>}

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
        <div className="min-w-0">
          <a data-testid="checklist-official-source" className="inline-flex min-h-11 items-center gap-1.5 font-semibold underline underline-offset-4"
            href={source.url} target="_blank" rel="noopener noreferrer" aria-label={copy.portal + ': ' + source.title}>
            {copy.portal}<ArrowUpRight size={16} className="shrink-0" aria-hidden="true" />
          </a>
          <p className="text-xs text-muted-foreground">{copy.checked}: <time data-testid="checklist-checked-on" dateTime={sources.checked}>{sources.checked}</time></p>
        </div>
        <button type="button" data-testid="checklist-clear" onClick={() => update(EMPTY)}
          className="min-h-11 rounded-lg border border-border px-3 py-1 text-sm font-medium hover:bg-muted focus-visible:ring-2 focus-visible:ring-primary">{copy.clear}</button>
      </div>
      <p className="mt-4 text-xs leading-relaxed text-muted-foreground">{copy.local}</p>
    </section>
  );
}
