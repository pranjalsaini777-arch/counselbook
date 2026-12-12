const demoWorker = new Worker(new URL('./demo-worker.js', document.currentScript.src));

window.browserChat = payload => new Promise((resolve, reject) => {
  const timer = setTimeout(() => {
    reject(new Error('The demo took too long to load. Reload the page and try again.'));
    demoWorker.terminate();
  }, 60_000);
  demoWorker.onmessage = ({data}) => {
    clearTimeout(timer);
    if (data.error) reject(new Error(data.error));
    else resolve(JSON.parse(data.result));
  };
  demoWorker.onerror = () => {
    clearTimeout(timer);
    reject(new Error('The demo search engine could not start. Reload the page and try again.'));
  };
  demoWorker.postMessage(JSON.stringify(payload));
});
