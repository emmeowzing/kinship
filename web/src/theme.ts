/** Plotly needs actual colors, not CSS var() strings. Use Lavenvale's light tokens. */
export const plotColors = {
  canvas: '#ffffff',
  paper: '#fdfbff',
  ink: '#25172f',
  plum: '#4b2f66',
  recorded: '#8b67ae',
  provisional: '#76508f',
  household: '#634079',
  extendedPerson: '#b65b24',
  extendedPersonDimmed: '#d2a98b',
};

export const branchColors: Record<string, string> = {
  'maternal-misso-paolini': '#76508f',
  'paternal-doyle': '#49633f',
  both: '#4b2f66',
  'fackler-leads': '#8b67ae',
};

export function branchColor(branch: string) {
  return branchColors[branch] ?? branchColors['fackler-leads'];
}
