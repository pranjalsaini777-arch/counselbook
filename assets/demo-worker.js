const cdn = 'https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';

async function download(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not load ${url}`);
  return response;
}

const ready = (async () => {
  importScripts(`${cdn}pyodide.js`);
  const [python, archive, manifest] = await Promise.all([
    loadPyodide({indexURL: cdn}),
    download('./runtime.zip').then(response => response.arrayBuffer()),
    download('./model.json').then(response => response.json()),
  ]);
  python.unpackArchive(archive, 'zip');
  const modelDir = '.models/potion-base-2M';
  python.FS.mkdirTree(modelDir);
  try {
    const model = await Promise.all(manifest.files.map(async name => [
      name, new Uint8Array(await (await download(`${manifest.base}${name}`)).arrayBuffer()),
    ]));
    for (const [name, bytes] of model) python.FS.writeFile(`${modelDir}/${name}`, bytes);
  } catch (error) {
    console.warn('Embedding files unavailable. Using keyword search.', error);
  }
  python.runPython('from browser_demo import answer_browser_chat, make_browser_handler\nchat_handler = make_browser_handler()');
  return python;
})();

self.onmessage = async ({data}) => {
  try {
    const python = await ready;
    python.globals.set('browser_payload', data);
    const result = python.runPython('answer_browser_chat(chat_handler, browser_payload)');
    self.postMessage({result});
  } catch (error) {
    console.error(error);
    self.postMessage({error: 'The demo could not load its search engine. Reload the page and try again.'});
  }
};
