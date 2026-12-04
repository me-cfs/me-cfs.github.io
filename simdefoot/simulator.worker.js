const runtimeUrl = 'https://cdn.jsdelivr.net/pyodide/v0.29.3/full/';
const sources = [
  'config.py',
  'conversions/ef_opta.py',
  'fsim.py',
  'simulate_match.py',
  'web_match.py',
];

async function loadEngine() {
  importScripts(runtimeUrl + 'pyodide.js');
  const engine = await loadPyodide({ indexURL: runtimeUrl });
  const [, files] = await Promise.all([
    engine.loadPackage('scipy'),
    Promise.all(sources.map(async (path) => {
      const response = await fetch('./model/' + path);
      if (!response.ok) throw new Error('Could not load ' + path);
      return response.text();
    })),
  ]);

  engine.FS.mkdir('/match');
  engine.FS.mkdir('/match/conversions');
  for (const [index, path] of sources.entries()) {
    engine.FS.writeFile('/match/' + path, files[index]);
  }

  return engine.runPython(`
import sys
sys.path.insert(0, "/match")
from web_match import simulate_json
simulate_json
`);
}

let simulate;

self.onmessage = async ({ data }) => {
  try {
    simulate ??= await loadEngine();
  } catch (error) {
    console.error(error);
    self.postMessage({ error: 'The match engine could not load. Try again.', unavailable: true });
    return;
  }

  try {
    self.postMessage(JSON.parse(simulate(JSON.stringify(data))));
  } catch (error) {
    console.error(error);
    self.postMessage({ error: 'The simulation failed. Try again.' });
  }
};
