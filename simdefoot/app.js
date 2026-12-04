const byId = (id) => document.getElementById(id);
const form = byId('match-form');
const runButton = byId('simulate');
const report = byId('report');
const error = byId('error');
const status = byId('status');
const sides = ['home', 'away'];

const ratingDrafts = {
  ef: { home: '1500', away: '1450' },
  opta: { home: '97.5', away: '94.9' },
};
let scale = 'ef';
let worker;
let busy = false;

const formatRating = new Intl.NumberFormat('en-GB', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  useGrouping: false,
}).format;
const formatChange = new Intl.NumberFormat('en-GB', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  signDisplay: 'exceptZero',
  useGrouping: false,
}).format;
const formatProbability = new Intl.NumberFormat('en-GB', {
  style: 'percent',
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
}).format;

form.addEventListener('change', (event) => {
  if (event.target.name !== 'scale') return;

  for (const side of sides) {
    ratingDrafts[scale][side] = byId(side + '-rating').value;
  }

  scale = event.target.value;
  for (const side of sides) {
    byId(side + '-rating').value = ratingDrafts[scale][side];
  }
  for (const label of form.querySelectorAll('.rating-label')) {
    label.textContent = scale === 'ef' ? 'EF rating' : 'Opta rating';
  }
});

function requestMatch(fixture) {
  return new Promise((resolve, reject) => {
    worker ??= new Worker(new URL('./simulator.worker.js', import.meta.url));
    worker.onmessage = ({ data }) => {
      if (!data.error) {
        resolve(data);
        return;
      }
      if (data.unavailable) {
        worker.terminate();
        worker = undefined;
      }
      reject(new Error(data.error));
    };
    worker.onerror = () => {
      worker.terminate();
      worker = undefined;
      reject(new Error('The match engine could not load. Try again.'));
    };
    worker.postMessage(fixture);
  });
}

function renderMatch(match, names) {
  for (const side of sides) {
    const team = match[side];
    byId(side + '-score').textContent = team.goals;
    byId(side + '-result-name').textContent = names[side];
    byId(side + '-xg').textContent = formatRating(team.xg);
    byId(side + '-ef').textContent = formatRating(team.ef);
    byId(side + '-new').textContent = formatRating(team.newEf);

    const change = byId(side + '-change');
    change.textContent = formatChange(team.change);
    change.classList.toggle('gain', team.change > 0);
    change.classList.toggle('loss', team.change < 0);
  }

  for (const [outcome, probability] of Object.entries(match.probabilities)) {
    byId(outcome + '-probability').textContent = formatProbability(probability);
    byId(outcome + '-bar').style.width = (probability * 100) + '%';
  }

  byId('seed-display').textContent = 'Seed ' + match.seed;
  const homeLabel = names.home || 'Home';
  const awayLabel = names.away || 'Away';
  status.textContent = 'Simulated score. ' + homeLabel + ' ' + match.home.goals
    + ', ' + awayLabel + ' ' + match.away.goals + '.';
}

async function simulate() {
  if (busy) return;

  busy = true;
  runButton.disabled = true;
  runButton.textContent = worker ? 'Simulating…' : 'Loading match engine…';
  report.setAttribute('aria-busy', 'true');
  error.hidden = true;
  status.textContent = '';

  const names = {
    home: byId('home-name').value.trim(),
    away: byId('away-name').value.trim(),
  };
  const fixture = {
    scale,
    home: byId('home-rating').value,
    away: byId('away-rating').value,
    seed: byId('seed').value,
  };
  try {
    const match = await requestMatch(fixture);
    renderMatch(match, names);
  } catch (failure) {
    error.textContent = failure.message;
    error.hidden = false;
  } finally {
    report.removeAttribute('aria-busy');
    runButton.textContent = 'Simulate match';
    runButton.disabled = false;
    busy = false;
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  simulate();
});

simulate();
