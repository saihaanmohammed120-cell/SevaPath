import React, { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../context/LanguageContext';
import sources from '../lib/service-checklist-sources.json';
import { guide as evaluateGuide } from "../lib/sourceGuide.mjs";
const guide = (question, language) => evaluateGuide(sources, question, language);

const labels = {
  en: ['Official-source guide', 'Preview · Passport and Driving Licence only', 'Ask a preparation question', 'Get guidance', 'Source checked', 'Back to SevaPath', 'Do not enter personal details. The guide does not send or save what you type.'],
  hi: ['आधिकारिक स्रोत गाइड', 'पूर्वावलोकन · केवल पासपोर्ट और ड्राइविंग लाइसेंस', 'आवेदन की तैयारी के बारे में पूछें', 'मार्गदर्शन देखें', 'स्रोत की जाँच', 'SevaPath पर वापस जाएँ', 'निजी जानकारी न दें। आपका सवाल भेजा या सहेजा नहीं जाता।'],
  ta: ['அதிகாரப்பூர்வ மூல வழிகாட்டி', 'முன்னோட்டம் · கடவுச்சீட்டு மற்றும் ஓட்டுநர் உரிமம் மட்டும்', 'விண்ணப்பத் தயாரிப்பு பற்றிக் கேளுங்கள்', 'வழிகாட்டலைப் பெறுக', 'மூலம் சரிபார்த்த தேதி', 'SevaPath-க்குத் திரும்புக', 'தனிப்பட்ட தகவல்களை உள்ளிட வேண்டாம். நீங்கள் தட்டச்சு செய்வது அனுப்பப்படவோ சேமிக்கப்படவோ மாட்டாது.'],
};

export default function SourceGuidePreview() {
  const { lang } = useLang();
  const language = Object.prototype.hasOwnProperty.call(labels, lang) ? lang : 'en';
  return <GuideForm key={language} language={language} />;
}

function GuideForm({ language }) {
  const answerRef = useRef(null);
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState(null);
  const [title, subtitle, prompt, submit, verified, back, privacy] = labels[language];

  function choose(service) {
    const next = sources.services[service].titles[language];
    answerRef.current?.focus();
    setResult(guide(next, language));
    setQuestion(next);
  }

  return (
    <section lang={language} className="mx-auto max-w-2xl px-4 pt-24 pb-12 [overflow-wrap:anywhere]">
      <Link className="inline-flex min-h-11 items-center text-sm underline" to="/">{back}</Link>
      <div className="rounded-2xl border border-border bg-card p-4 sm:p-7">
        <p className="text-sm font-medium text-muted-foreground">{subtitle}</p>
        <h1 className="mt-2 text-2xl font-semibold">{title}</h1>
        <form className="mt-5 grid gap-2" onSubmit={event => {
          event.preventDefault();
          setResult(guide(question, language));
        }}>
          <label className="text-sm font-semibold" htmlFor="source-guide-question">{prompt}</label>
          <textarea required maxLength={300} rows={3} id="source-guide-question"
            autoComplete="off" aria-describedby="source-guide-privacy" value={question}
            onChange={event => { setQuestion(event.target.value); setResult(null); }}
            className="w-full rounded-lg border border-border bg-background p-3 focus-visible:ring-2 focus-visible:ring-primary" />
          <p id="source-guide-privacy" className="text-sm text-muted-foreground">{privacy}</p>
          <button type="submit" className="mt-1 min-h-11 rounded-lg bg-primary px-4 py-2 font-semibold text-primary-foreground focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
            {submit}
          </button>
        </form>
        <div className={result ? 'mt-5 rounded-xl border border-border p-4' : ''}>
          <p ref={answerRef} tabIndex={-1} role="status" aria-atomic="true" data-testid="source-guide-status">{result?.text}</p>
          {result?.kind === 'clarify' && (
            <div className="mt-2 flex flex-wrap gap-2">
              {Object.entries(sources.services).map(([id, source]) => (
                <button key={id} type="button" onClick={() => choose(id)}
                  className="min-h-11 rounded-lg border border-border px-3 focus-visible:ring-2 focus-visible:ring-primary">
                  {source.titles[language]}
                </button>
              ))}
            </div>
          )}
          {result?.url && (
            <div className="mt-2">
              <a className="inline-flex min-h-11 items-center font-medium underline" href={result.url} target="_blank" rel="noopener noreferrer">{result.sourceTitle}</a>
              <p className="text-sm text-muted-foreground">{verified}: <time dateTime={result.checked}>{result.checked}</time></p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
