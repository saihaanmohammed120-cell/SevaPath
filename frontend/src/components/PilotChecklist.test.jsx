import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import PilotChecklist, { checklistSourceIsCurrent } from './PilotChecklist';
import sources from '../lib/pilot-checklist-sources.json';

const key = 'sevapath-pilot-checklist-v1';
const find = (id) => document.querySelector(`[data-testid="pilot-checklist-${id}"]`);
let container;
let root;

beforeEach(() => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  jest.useFakeTimers('modern');
  jest.setSystemTime(new Date(sources.checked));
  localStorage.clear();
  container = document.createElement('div');
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
  localStorage.clear();
  jest.restoreAllMocks();
  jest.useRealTimers();
  delete global.IS_REACT_ACT_ENVIRONMENT;
});

function render(lang = 'en') {
  act(() => root.render(<PilotChecklist lang={lang} />));
}

function choose(service) {
  const select = find('service');
  act(() => {
    select.value = service;
    select.dispatchEvent(new Event('change', { bubbles: true }));
  });
}

it('uses the correct official link, keeps two separate lists, and restores ticks after remount', () => {
  render('ta');
  expect(find('toggle').textContent).toBe('தயாரிப்புப் பட்டியல்');
  expect(find('official-source').href).toBe(sources.services.passport.url);
  expect(find('checked-on').dateTime).toBe(sources.checked);
  act(() => find('step-0').click());
  choose('driving');
  expect(find('official-source').href).toBe(sources.services.driving.url);
  expect(find('step-0').checked).toBe(false);
  act(() => find('step-1').click());
  act(() => root.render(null));
  render('hi');
  expect(find('step-0').checked).toBe(true);
  choose('driving');
  expect(find('step-1').checked).toBe(true);
  act(() => find('clear').click());
  expect(find('step-1').checked).toBe(false);
  choose('passport');
  expect(find('step-0').checked).toBe(true);
  act(() => find('clear').click());
  expect(localStorage.getItem(key)).toBe(null);
});

it('ignores malformed saved data and keeps the checklist usable when saving fails', () => {
  localStorage.setItem(key, '{not JSON');
  const error = jest.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw Error('denied'); });
  render();
  expect(find('step-0').checked).toBe(false);
  act(() => find('step-0').click());
  expect(find('step-0').checked).toBe(true);
  expect(container.querySelector('[role="status"]').textContent).toContain('not be saved');
  error.mockRestore();
});

it('expires instructions without suppressing the official link', () => {
  expect(checklistSourceIsCurrent('2026-12-06', 90, new Date('2027-03-06'))).toBe(true);
  expect(checklistSourceIsCurrent('2026-12-06', 90, new Date('2027-03-07'))).toBe(false);
  expect(checklistSourceIsCurrent('2026-12-06', 90, new Date('2026-12-05'))).toBe(false);
  jest.setSystemTime(new Date(Date.parse(sources.checked) + (sources.maxAgeDays + 1) * 86400000));
  render();
  expect(find('step-0')).toBe(null);
  expect(container.querySelector('[role="status"]').textContent).toContain('due for review');
  expect(find('official-source').href).toBe(sources.services.passport.url);
});
