'use strict';

const chat = document.getElementById('chat');
const form = document.getElementById('ask-form');
const input = document.getElementById('question');
const send = document.getElementById('send');
const areaSelect = document.getElementById('area-select');
const areas = new Set(Array.from(areaSelect.options, option => option.value));
const samples = Array.from(document.querySelectorAll('[data-sample]'));
const starter = document.getElementById('starter-prompts');
const examples = document.getElementById('examples');
const thread = document.getElementById('thread-scroll');
const app = document.getElementById('app');
const main = document.getElementById('main');
const sidebar = document.getElementById('sidebar');
const sidebarToggle = document.getElementById('toggle-sidebar');
const sidebarClose = document.getElementById('close-sidebar');
const sidebarScrim = document.getElementById('sidebar-scrim');
const narrowScreen = window.matchMedia('(max-width: 760px)');
const sourceDialog = document.getElementById('citation-dialog');
const library = document.getElementById('official-sources');
const pinnedSection = document.getElementById('pinned-section');
const pinnedList = document.getElementById('pinned-references');
const answerSources = document.getElementById('answer-sources');
const answerSourceList = document.getElementById('answer-references');
const announcement = document.getElementById('pin-announcement');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const newChatButton = document.getElementById('new-chat');
const recentList = document.getElementById('recent-chats');
const historyEmpty = document.getElementById('history-empty');
const historyStatus = document.getElementById('history-storage');
const deleteDialog = document.getElementById('delete-chat-dialog');
const chatKeyPrefix = 'counselbook.chat.v1.';
const activeChatKey = 'counselbook.active-chat.v1';

let submitting = false;
let visibleReferences = [];
const pinned = new Map();
const conversations = new Map();
let activeChatId = null;
let historyStorage;
let pendingDeletion;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function officialLink(url, text, className) {
  const link = element('a', className, text);
  if (/^https:\/\//i.test(url)) link.href = url;
  link.target = '_blank';
  link.rel = 'noreferrer';
  return link;
}

function updateComposer() {
  send.disabled = submitting || !input.value.trim();
  input.style.height = 'auto';
  input.style.height = `${input.scrollHeight + 1}px`;
}

function selectArea(area) {
  areaSelect.value = areas.has(area) ? area : 'auto';
  for (const sample of samples) {
    sample.hidden = areaSelect.value === 'auto' ? !sample.hasAttribute('data-featured') : sample.dataset.sample !== areaSelect.value;
  }
}

areaSelect.addEventListener('change', () => selectArea(areaSelect.value));
for (const sample of samples) {
  sample.addEventListener('click', () => {
    selectArea(sample.dataset.sample);
    input.value = sample.querySelector('.sample-text').textContent.trim();
    examples.open = false;
    updateComposer();
    input.focus({preventScroll: true});
  });
}

function setSidebar(open) {
  const overlay = narrowScreen.matches && open;
  sidebar.hidden = !open;
  sidebarScrim.hidden = !overlay;
  main.inert = overlay;
  app.dataset.sidebar = open ? 'open' : 'closed';
  sidebarToggle.setAttribute('aria-expanded', String(open));
  if (overlay) sidebarClose.focus();
}

function closeSidebar() {
  setSidebar(false);
  sidebarToggle.focus();
}

sidebarToggle.addEventListener('click', () => setSidebar(sidebar.hidden));
sidebarClose.addEventListener('click', closeSidebar);
sidebarScrim.addEventListener('click', closeSidebar);
sidebar.addEventListener('keydown', event => {
  if (event.key === 'Escape' && narrowScreen.matches && !deleteDialog.open) closeSidebar();
});
narrowScreen.addEventListener('change', () => setSidebar(!narrowScreen.matches));
setSidebar(!narrowScreen.matches);

function scrollToLatest(behavior = 'instant') {
  thread.scrollTo({top: thread.scrollHeight, behavior});
}

function referenceKey(reference) {
  return `${reference.url}\n${reference.locator}`;
}

function updatePinAction(button) {
  const isPinned = pinned.has(button.dataset.referenceKey);
  button.textContent = isPinned ? 'Unpin source' : 'Pin source';
  button.setAttribute('aria-pressed', String(isPinned));
}

function pinAction(reference) {
  const key = referenceKey(reference);
  const button = element('button', 'pin-action');
  button.type = 'button';
  button.dataset.referenceKey = key;
  updatePinAction(button);
  button.addEventListener('click', () => {
    const wasPinned = pinned.delete(key);
    if (!wasPinned) pinned.set(key, reference);
    renderInspector();
    announcement.textContent = `${wasPinned ? 'Unpinned' : 'Pinned'} ${reference.locator}.`;
    const replacement = Array.from(sourceDialog.querySelectorAll('.pin-action'))
      .find(control => control.dataset.referenceKey === key);
    (replacement ?? library.querySelector('summary')).focus({preventScroll: true});
  });
  return button;
}

function inspectorEntry(reference) {
  const item = element('li');
  item.append(
    element('strong', null, reference.title),
    element('p', 'reference-locator', reference.locator),
    element('span', 'reference-jurisdiction', reference.jurisdiction),
  );
  if (reference.excerpt) {
    item.append(element('p', 'source-excerpt', reference.excerpt));
  }
  const metadata = [reference.documentType, reference.checkedDate && `Checked ${reference.checkedDate}`].filter(Boolean);
  if (metadata.length) item.append(element('p', 'reference-jurisdiction', metadata.join(' · ')));
  const actions = element('div', 'reference-actions');
  actions.append(officialLink(reference.url, 'Open official source', 'reference-citation'), pinAction(reference));
  item.append(actions);
  return item;
}

function renderInspector() {
  pinnedSection.hidden = pinned.size === 0;
  pinnedList.replaceChildren(...Array.from(pinned.values(), inspectorEntry));
  answerSources.hidden = visibleReferences.length === 0;
  answerSourceList.replaceChildren(...visibleReferences.map(inspectorEntry));
}

function openSources(references = []) {
  visibleReferences = references;
  library.open = references.length === 0;
  renderInspector();
  sourceDialog.showModal();
  sourceDialog.querySelector('.inspector-content').scrollTop = 0;
}

document.getElementById('open-sources').addEventListener('click', () => openSources());

function assistantHeader() {
  const header = element('header', 'message-header');
  const mark = element('span', 'assistant-mark', '§');
  mark.setAttribute('aria-hidden', 'true');
  header.append(mark, element('span', 'message-author', 'Counselbook'));
  return header;
}

function showAnswer(message, data) {
  message.replaceChildren(assistantHeader());

  const sourceMap = new Map(data.sources.map(source => [source.citation_number, source]));
  const references = new Map();
  if (data.claims.length) {
    const body = element('div', 'answer-body');
    for (const claim of data.claims) {
      const source = sourceMap.get(claim.citation.number);
      const reference = {
        ...claim.citation,
        jurisdiction: source?.jurisdiction ?? 'India',
        excerpt: source?.text,
        documentType: source?.document_type,
        checkedDate: source?.checked_date,
      };
      references.set(referenceKey(reference), reference);
      body.append(element('p', 'message-answer', claim.text));
    }
    message.append(body);
  } else {
    message.append(element('p', 'message-answer', data.answer));
  }

  if (references.size || data.evidence_status === 'insufficient_evidence') {
    const label = references.size ? 'View sources' : 'Browse the official source library';
    const sourceButton = element('button', 'answer-source-button', label);
    sourceButton.type = 'button';
    sourceButton.setAttribute('aria-haspopup', 'dialog');
    sourceButton.setAttribute('aria-controls', sourceDialog.id);
    sourceButton.addEventListener('click', () => openSources(Array.from(references.values())));
    message.append(sourceButton);
  }
}

function questionMessage(question) {
  const message = element('article', 'message message-user');
  message.setAttribute('aria-label', 'Your question');
  message.append(element('p', 'message-question', question));
  return message;
}

function parseConversation(value) {
  if (!value) return null;
  try {
    const saved = JSON.parse(value);
    if (Number.isFinite(saved?.updatedAt) && Array.isArray(saved.turns) && saved.turns.length && saved.turns.every(turn =>
      typeof turn?.question === 'string' && typeof turn.answer?.answer === 'string' &&
      Array.isArray(turn.answer.claims) && turn.answer.claims.every(claim => claim?.citation?.url) &&
      Array.isArray(turn.answer.sources) && turn.answer.sources.every(source => source?.source_url)
    )) return saved;
  } catch {
    // Ignore an unreadable entry so it cannot prevent the other chats from opening.
  }
  return null;
}

function setActiveChat(id) {
  activeChatId = id;
  try {
    if (id) sessionStorage.setItem(activeChatKey, id);
    else sessionStorage.removeItem(activeChatKey);
  } catch {
    // The transcript can still be opened manually if session storage is unavailable.
  }
}

function renderHistory() {
  const entries = Array.from(conversations).sort((left, right) => right[1].updatedAt - left[1].updatedAt);
  recentList.replaceChildren(...entries.map(([id, saved]) => {
    const question = saved.turns[0].question;
    const item = element('li');
    const open = element('button', 'history-open');
    open.type = 'button';
    open.title = question;
    if (id === activeChatId) open.setAttribute('aria-current', 'true');
    open.append(element('span', null, question));
    open.addEventListener('click', () => openConversation(id, true));

    const remove = element('button', 'history-delete', '×');
    remove.type = 'button';
    remove.title = 'Delete chat';
    remove.setAttribute('aria-label', `Delete chat: ${question}`);
    remove.addEventListener('click', () => {
      pendingDeletion = id;
      deleteDialog.returnValue = 'cancel';
      deleteDialog.showModal();
    });
    item.append(open, remove);
    return item;
  }));
  historyEmpty.hidden = entries.length > 0;
  recentList.hidden = entries.length === 0;
}

function openConversation(id, focus = false) {
  const saved = conversations.get(id);
  setActiveChat(saved ? id : null);
  input.value = '';
  selectArea(saved?.area);
  updateComposer();
  starter.hidden = Boolean(saved);
  examples.open = false;
  const messages = document.createDocumentFragment();
  for (const turn of saved?.turns ?? []) {
    const answer = element('article', 'message message-answer-block');
    showAnswer(answer, turn.answer);
    messages.append(questionMessage(turn.question), answer);
  }
  chat.replaceChildren(messages);
  renderHistory();
  if (saved) scrollToLatest();
  else thread.scrollTop = 0;
  if (focus) {
    if (narrowScreen.matches) setSidebar(false);
    main.focus({preventScroll: true});
  }
}

function saveTurn(question, answer) {
  const id = activeChatId ?? crypto.getRandomValues(new Uint32Array(4)).join('-');
  const key = `${chatKeyPrefix}${id}`;
  let previous = conversations.get(id);
  try {
    const stored = parseConversation(historyStorage?.getItem(key));
    if (stored && (!previous || stored.updatedAt > previous.updatedAt)) previous = stored;
  } catch {
    // The copy in this tab can still be used when browser storage is unavailable.
  }
  const saved = {area: areaSelect.value, updatedAt: Date.now(), turns: [...(previous?.turns ?? []), {question, answer}]};
  conversations.set(id, saved);
  try {
    historyStorage?.setItem(key, JSON.stringify(saved));
  } catch {
    historyStatus.textContent = 'Latest changes could not be saved. They are available in this tab.';
  }
  setActiveChat(id);
  renderHistory();
}

function loadHistory() {
  let selected;
  try {
    historyStorage = window.localStorage;
    for (const key of Object.keys(historyStorage)) {
      if (!key.startsWith(chatKeyPrefix)) continue;
      const saved = parseConversation(historyStorage.getItem(key));
      if (saved) conversations.set(key.slice(chatKeyPrefix.length), saved);
    }
  } catch {
    historyStorage = undefined;
    historyStatus.textContent = 'Browser storage is unavailable. Chats stay in this tab.';
  }
  try {
    selected = sessionStorage.getItem(activeChatKey);
  } catch {
    // Opening the app without a selected conversation still shows the history list.
  }
  openConversation(selected);
}

newChatButton.addEventListener('click', () => {
  openConversation(null, true);
  if (!narrowScreen.matches) input.focus({preventScroll: true});
});
deleteDialog.addEventListener('close', () => {
  const id = pendingDeletion;
  pendingDeletion = null;
  if (deleteDialog.returnValue !== 'delete' || !id) return;
  try {
    historyStorage?.removeItem(`${chatKeyPrefix}${id}`);
  } catch {
    historyStatus.textContent = 'This chat could not be deleted from browser storage.';
    return;
  }
  conversations.delete(id);
  if (id === activeChatId) openConversation(null);
  else renderHistory();
  newChatButton.focus();
});

window.addEventListener('storage', event => {
  if (event.storageArea !== historyStorage) return;
  if (event.key === null) conversations.clear();
  else {
    if (!event.key.startsWith(chatKeyPrefix)) return;
    const id = event.key.slice(chatKeyPrefix.length);
    const saved = parseConversation(event.newValue);
    if (saved) conversations.set(id, saved);
    else conversations.delete(id);
  }
  if (activeChatId && !conversations.has(activeChatId)) openConversation(null);
  else renderHistory();
});

loadHistory();

function setSubmitting(busy) {
  submitting = busy;
  newChatButton.disabled = busy;
  recentList.inert = busy;
  if (busy) send.setAttribute('aria-busy', 'true');
  else send.removeAttribute('aria-busy');
  updateComposer();
}

input.addEventListener('input', updateComposer);
input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!send.disabled) form.requestSubmit();
  }
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question || submitting) return;
  const requestedArea = areaSelect.value;
  const history = (conversations.get(activeChatId)?.turns ?? [])
    .slice(-8)
    .flatMap(turn => turn.answer.area ? [{
      area: turn.answer.area,
      question: turn.answer.resolved_question ?? turn.question,
    }] : []);
  starter.hidden = true;

  const answer = element('article', 'message message-answer-block');
  const waiting = element('p', 'message-working', 'Checking official sources…');
  waiting.setAttribute('role', 'status');
  answer.append(assistantHeader(), waiting);
  chat.append(questionMessage(question), answer);
  input.value = '';
  setSubmitting(true);
  scrollToLatest();

  try {
    const payload = {question, area: requestedArea, history};
    let data;
    if (window.browserChat) {
      data = await window.browserChat(payload);
    } else {
      const response = await fetch(form.getAttribute('action'), {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload),
      });
      data = await response.json();
    }
    if (data.error) throw new Error(data.error);
    if (!answer.isConnected) return;
    const followAnswer = thread.scrollHeight - thread.clientHeight - thread.scrollTop < 40;
    showAnswer(answer, data);
    saveTurn(question, data);
    if (followAnswer) scrollToLatest(reducedMotion.matches ? 'instant' : 'smooth');
  } catch (error) {
    if (!answer.isConnected) return;
    answer.replaceChildren(assistantHeader(), element('p', 'message-answer', `I couldn't process that question. ${error.message}`));
    if (!input.value && areaSelect.value === requestedArea) input.value = question;
  } finally {
    setSubmitting(false);
  }
});
