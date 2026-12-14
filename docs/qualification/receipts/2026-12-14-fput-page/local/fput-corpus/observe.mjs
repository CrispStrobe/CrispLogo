import {runLogo} from './application.mjs';
const observations = [];
for (let index = 0; index < 3; index++) {
  let output = '';
  const diagnostics = [];
  const status = runLogo({write(text) { output += text; }, diagnostic(value) { diagnostics.push(value); }});
  observations.push({status, output, diagnostics});
}
process.stdout.write(JSON.stringify(observations));
