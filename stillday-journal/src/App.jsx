import { useEffect, useMemo, useState } from 'react';
import './App.css';

const STORAGE_KEY = 'stillday-journal-entries-v1';
const moods = [
  { id: 'great', label: 'Great', emoji: '☀️', score: 5 },
  { id: 'good', label: 'Good', emoji: '🌤️', score: 4 },
  { id: 'okay', label: 'Okay', emoji: '☁️', score: 3 },
  { id: 'low', label: 'Low', emoji: '🌧️', score: 2 },
  { id: 'difficult', label: 'Difficult', emoji: '🌩️', score: 1 },
];
const positiveWords = ['good', 'grateful', 'calm', 'happy', 'hopeful', 'proud', 'peaceful', 'enjoyed', 'love', 'better', 'excited', 'relaxed', 'connected', 'accomplished', 'fun'];
const challengingWords = ['sad', 'anxious', 'anxiety', 'stressed', 'stress', 'tired', 'lonely', 'overwhelmed', 'hard', 'difficult', 'angry', 'upset', 'worried', 'exhausted', 'afraid', 'hopeless'];
const negationWords = new Set(['not', 'never', 'no', "don't", 'dont', "can't", 'cant', 'isnt', "isn't", 'wasnt', "wasn't"]);

function readEntries() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    if (!Array.isArray(saved)) return [];
    return saved.filter((entry) => entry && typeof entry === 'object'
      && typeof entry.id === 'string'
      && typeof entry.text === 'string'
      && moods.some((mood) => mood.id === entry.mood)
      && typeof entry.date === 'string'
      && /^\d{4}-\d{2}-\d{2}$/.test(entry.date)
      && Number.isFinite(Date.parse(`${entry.date}T12:00:00`)))
      .map((entry) => ({ ...entry, createdAt: Number.isFinite(entry.createdAt) ? entry.createdAt : 0 }));
  } catch {
    return [];
  }
}

function getMood(id) { return moods.find((mood) => mood.id === id) || moods[2]; }
function localDate(date = new Date()) {
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 10);
}
function formatDate(date, options = { month: 'short', day: 'numeric' }) {
  return new Intl.DateTimeFormat('en', options).format(new Date(`${date}T12:00:00`));
}
function analyzeText(text) {
  const words = text.toLowerCase().match(/[a-z']+/g) || [];
  let positive = 0;
  let challenging = 0;
  words.forEach((word, index) => {
    const negated = words.slice(Math.max(0, index - 2), index).some((previous) => negationWords.has(previous));
    if (positiveWords.includes(word)) {
      if (negated) challenging += 1;
      else positive += 1;
    }
    if (challengingWords.includes(word)) {
      if (negated) positive += 1;
      else challenging += 1;
    }
  });
  if (!words.length || positive + challenging === 0) return { label: 'A moment to reflect', tone: 'neutral', detail: 'Your words can hold more than a score. How would you describe this moment?' };
  const ratio = (positive - challenging) / Math.max(positive + challenging, 1);
  if (ratio > 0.25) return { label: 'Leaning positive', tone: 'positive', detail: 'Some uplifting language showed up in your entry. Does that fit how you felt?' };
  if (ratio < -0.25) return { label: 'A little heavy', tone: 'challenging', detail: 'Your entry includes some challenging words. Be gentle with yourself today.' };
  return { label: 'A mix of feelings', tone: 'neutral', detail: 'There may be a few things happening at once. That’s okay.' };
}

function App() {
  const [entries, setEntries] = useState(readEntries);
  const [selectedMood, setSelectedMood] = useState('');
  const [text, setText] = useState('');
  const [activeTab, setActiveTab] = useState('all');
  const [showAll, setShowAll] = useState(false);
  const [notice, setNotice] = useState('');
  const today = localDate();

  const [storageError, setStorageError] = useState(false);
  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
      setStorageError(false);
    } catch {
      setStorageError(true);
    }
  }, [entries]);
  const sortedEntries = useMemo(() => [...entries].sort((a, b) => b.date.localeCompare(a.date) || b.createdAt - a.createdAt), [entries]);
  const weekEntries = useMemo(() => {
    const start = new Date(); start.setDate(start.getDate() - 6); start.setHours(0, 0, 0, 0);
    const end = new Date(); end.setHours(23, 59, 59, 999);
    return entries.filter((entry) => {
      const date = new Date(`${entry.date}T12:00:00`);
      return date >= start && date <= end;
    });
  }, [entries]);
  const average = weekEntries.length ? weekEntries.reduce((sum, entry) => sum + getMood(entry.mood).score, 0) / weekEntries.length : 0;
  const filteredEntries = sortedEntries.filter((entry) => activeTab === 'all' || entry.mood === activeTab);
  const displayedEntries = showAll ? filteredEntries : filteredEntries.slice(0, 4);

  function saveEntry(event) {
    event.preventDefault();
    if (!text.trim()) { setNotice('Add a few words before saving your entry.'); return; }
    if (!selectedMood) { setNotice('Choose the mood that feels closest to you.'); return; }
    setEntries((current) => [{ id: globalThis.crypto?.randomUUID?.() || String(Date.now()), date: today, createdAt: Date.now(), mood: selectedMood, text: text.trim() }, ...current]);
    setText(''); setSelectedMood(''); setNotice('Your entry is saved on this device.');
    window.setTimeout(() => setNotice(''), 3500);
  }
  function deleteEntry(id) { setEntries((current) => current.filter((entry) => entry.id !== id)); }
  function exportEntries() {
    const blob = new Blob([JSON.stringify(sortedEntries, null, 2)], { type: 'application/json' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'stillday-journal.json';
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#home" aria-label="Stillday home"><span className="brand-mark">s</span><span>stillday<span className="brand-dot">.</span></span></a>
        <p className="sidebar-label">YOUR SPACE</p>
        <nav className="side-nav" aria-label="Main navigation">
          <a className="nav-link active" href="#journal"><span className="nav-icon">✎</span> Journal</a>
          <a className="nav-link" href="#insights"><span className="nav-icon">◷</span> Mood trends</a>
        </nav>
        <div className="sidebar-bottom">
          <div className="privacy-card"><span className="privacy-icon">⌑</span><strong>Your words stay yours.</strong><p>Entries are stored only in this browser, on this device.</p></div>
          <a className="help-link" href="#support"><span>♡</span> Need a little support?</a>
          <div className="profile"><div className="avatar">✿</div><div><strong>Your journal</strong><span>A space for you</span></div><span className="more">···</span></div>
        </div>
      </aside>

      <main className="main-content" id="home">
        <header className="topbar"><div className="breadcrumb">Your space <span>/</span> <strong>Journal</strong></div><div className="topbar-right"><span className="today-label">A new page, whenever you’re ready</span><div className="avatar small">✿</div></div></header>
        <div className="page-wrap">
          <section className="welcome"><div><div className="eyebrow"><span className="sun-icon">✳</span> YOUR PERSONAL JOURNAL</div><h1>A little space to <em>check in.</em></h1><p>There’s no right way to feel. Take a breath, and meet yourself where you are.</p></div><div className="welcome-art" aria-hidden="true"><span className="art-sun">✳</span><span className="art-leaf leaf-one">⌒</span><span className="art-leaf leaf-two">⌒</span><span className="art-ground" /></div></section>

          <div className="content-grid">
            <div className="primary-column">
              <section className="card checkin-card" id="journal">
                <div className="card-heading"><div><span className="section-kicker">TODAY · {formatDate(today, { weekday: 'long', month: 'long', day: 'numeric' }).toUpperCase()}</span><h2>How are you feeling?</h2><p>Start with a mood, then write whatever comes to mind.</p></div><span className="heading-spark">✳</span></div>
                <form onSubmit={saveEntry}>
                  <div className="mood-picker" role="group" aria-label="Choose your mood">{moods.map((mood) => <button key={mood.id} type="button" onClick={() => setSelectedMood(mood.id)} className={`mood-option ${selectedMood === mood.id ? 'selected' : ''}`} aria-pressed={selectedMood === mood.id}><span className="mood-emoji">{mood.emoji}</span><span>{mood.label}</span></button>)}</div>
                  <label className="sr-only" htmlFor="journal-entry">Write about what’s on your mind</label>
                  <div className="editor-wrap"><textarea id="journal-entry" value={text} onChange={(event) => setText(event.target.value)} placeholder="What’s on your mind? It can be a big thing, a small thing, or just a few words…" rows="5" maxLength="4000" /><div className="editor-footer"><span>✧ &nbsp;Just for you. Take your time.</span><span>{text.length} / 4000</span></div></div>
                  <div className="form-actions"><p>⌑ &nbsp;Only saved in this browser</p><button type="submit" className="primary-button">Save today’s entry <span>↗</span></button></div>
                  {notice && <p className="notice" role="status">{storageError ? 'Entry added for this session, but browser storage failed. Export it before closing this page.' : notice}</p>}
                  {storageError && <p className="storage-warning" role="alert">Browser storage is unavailable or full. Export your entries before closing this page.</p>}
                </form>
              </section>

              <section className="card entries-card">
                <div className="entries-header"><div><span className="section-kicker">YOUR REFLECTIONS</span><h2>Recent entries <span className="entry-count">{entries.length}</span></h2></div><button className="text-button" type="button" onClick={exportEntries} disabled={!entries.length}>Export entries <span>↓</span></button></div>
                <div className="filter-row" role="group" aria-label="Filter entries by mood"><button className={activeTab === 'all' ? 'filter active-filter' : 'filter'} onClick={() => setActiveTab('all')}>All entries</button>{moods.map((mood) => <button key={mood.id} className={activeTab === mood.id ? 'filter active-filter' : 'filter'} onClick={() => setActiveTab(mood.id)}>{mood.emoji} {mood.label}</button>)}</div>
                {displayedEntries.length ? <div className="entry-list">{displayedEntries.map((entry) => { const mood = getMood(entry.mood); const analysis = analyzeText(entry.text); return <article className="entry-item" key={entry.id}><div className="entry-date"><span>{formatDate(entry.date, { weekday: 'short' }).toUpperCase()}</span><strong>{formatDate(entry.date, { day: '2-digit' })}</strong><span>{formatDate(entry.date, { month: 'short' }).toUpperCase()}</span></div><div className="entry-body"><div className="entry-meta"><span className={`mood-tag mood-${mood.id}`}>{mood.emoji} Feeling {mood.label.toLowerCase()}</span><span className="entry-time">{new Date(entry.createdAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</span><button className="delete-entry" type="button" onClick={() => deleteEntry(entry.id)} aria-label="Delete this entry">×</button></div><p className="entry-text">{entry.text}</p><div className={`reflection-note ${analysis.tone}`}><span>✧</span><span><strong>{analysis.label}.</strong> {analysis.detail}</span></div></div></article>; })}</div> : <div className="empty-state"><span>✎</span><strong>{entries.length ? 'No entries with this mood yet.' : 'Your story starts here.'}</strong><p>{entries.length ? 'Try another mood filter to see more.' : 'Whenever you’re ready, write a little about today.'}</p></div>}
                {filteredEntries.length > 4 && <button className="load-more" onClick={() => setShowAll((value) => !value)}>{showAll ? 'Show fewer entries' : 'See all entries'} <span>{showAll ? '↑' : '↓'}</span></button>}
              </section>
            </div>

            <aside className="right-column">
              <section className="card trends-card" id="insights"><div className="trends-heading"><div><span className="section-kicker">A GENTLE LOOK BACK</span><h2>Your mood, lately</h2></div><span className="trend-icon">⌁</span></div><p className="trend-caption">Your check-ins over the last 7 days</p><div className="chart" role="img" aria-label="Mood check-ins over the last seven days"><div className="chart-grid"><span>Great</span><span>Good</span><span>Okay</span><span>Low</span><span>Difficult</span><div className="chart-lines"><i /><i /><i /><i /><i /></div><div className="chart-bars">{Array.from({ length: 7 }, (_, index) => { const day = new Date(); day.setDate(day.getDate() - 6 + index); const key = localDate(day); const entry = [...weekEntries].filter((item) => item.date === key).sort((a, b) => b.createdAt - a.createdAt)[0]; const mood = entry ? getMood(entry.mood) : null; return <div className="chart-day" key={key}><div className={`bar-slot ${mood ? `bar-${mood.id}` : ''}`} title={mood ? `${formatDate(key)}: ${mood.label}` : `${formatDate(key)}: no check-in`}>{mood && <span>{mood.emoji}</span>}</div><small>{formatDate(key, { weekday: 'narrow' })}</small></div>; })}</div></div></div><div className="trend-summary"><div className="average-mood"><span className="average-emoji">{weekEntries.length ? moods.reduce((closest, mood) => Math.abs(mood.score - average) < Math.abs(closest.score - average) ? mood : closest, moods[0]).emoji : '♡'}</span><div><strong>{weekEntries.length ? average >= 3.6 ? 'Mostly good' : average >= 2.6 ? 'A mixed week' : 'A tender week' : 'No check-ins yet'}</strong><span>{weekEntries.length ? `${weekEntries.length} ${weekEntries.length === 1 ? 'check-in' : 'check-ins'} this week` : 'Your first check-in awaits'}</span></div></div></div><p className="trend-footnote">Mood is personal. This is just a snapshot of the moments you chose to share.</p></section>

              <section className="support-card" id="support"><div className="support-top"><span className="support-heart">♡</span><span className="support-tag">A REMINDER</span></div><h2>You don’t have to<br />figure it out alone.</h2><p>If things feel heavy, reaching out to someone you trust can be a good first step.</p><a href="https://findahelpline.com/" target="_blank" rel="noreferrer">Find support near you <span>↗</span></a><div className="support-decoration">✳</div></section>
              <section className="crisis-card"><div className="crisis-icon">!</div><div><strong>Need urgent help?</strong><p>If you may hurt yourself or someone else, call your local emergency number now. In the U.S. or Canada, call or text <a href="tel:988">988</a>. Elsewhere, find a local crisis line at <a href="https://findahelpline.com/" target="_blank" rel="noreferrer">findahelpline.com</a>.</p></div></section>
            </aside>
          </div>
          <footer className="page-footer"><span>Made for the moments in between. <span className="footer-spark">✳</span></span><button type="button" onClick={() => document.getElementById('disclaimer').showModal()}>A note about this space</button></footer>
        </div>
      </main>
      <dialog id="disclaimer" className="disclaimer-dialog"><button className="dialog-close" onClick={() => document.getElementById('disclaimer').close()} aria-label="Close">×</button><span className="section-kicker">A NOTE ABOUT THIS SPACE</span><h2>A journal, not a diagnosis.</h2><p>Stillday offers simple, automated reflections on words you write. These reflections can miss context, may not match how you feel, and are not a mental-health assessment or a substitute for professional care.</p><p>Your entries are stored locally in this browser. Anyone with access to this device or browser profile may be able to see them. Export or delete entries whenever you like.</p><p>If you’re in immediate danger, contact local emergency services. In the U.S. or Canada, call or text 988. If you’re elsewhere, visit <a href="https://findahelpline.com/" target="_blank" rel="noreferrer">findahelpline.com</a> to find support in your country.</p><button className="primary-button dialog-ok" onClick={() => document.getElementById('disclaimer').close()}>Got it</button></dialog>
    </div>
  );
}

export default App;
