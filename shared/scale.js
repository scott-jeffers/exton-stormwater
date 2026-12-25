/* The site was drawn on a very large monitor. On a laptop the whole page shrinks, as Chrome's zoom button would do it:
   80% in windows up to 1600 wide, growing evenly to 100% at 2000. Phones and tablets without a mouse stay at 100%, and so do larger windows.
   This sets --k (the scale) and the class "shrunk" on <html>; atlas.css does the shrinking. Load it in <head>, before the first paint.
   The flood watches fill the screen already and don't load this file.
   It goes by the outer width of the window, which the visitor's own zoom does not change, so that zoom still works on top of this one.
   Same file as scott-jeffers/indian-river site/scale.js. */
{
const root = document.documentElement, can = window.CSS?.supports?.('zoom', '0.8');
let was = null;
const fit = () => {
  const w = Math.min(outerWidth || innerWidth, screen.availWidth || Infinity), glass = w * devicePixelRatio;
  // Firefox does count its own zoom in the outer width: the same glass with new pixels is a zoom, not a new window
  if (was && was.dpr !== devicePixelRatio && Math.abs(glass / was.glass - 1) < .02) return;
  was = {dpr: devicePixelRatio, glass};
  const small = Math.min(screen.width, screen.height) < 600 || !matchMedia('(any-pointer: fine)').matches, k = !can || small ? 1 : Math.round(Math.min(1, Math.max(.8, w / 2000)) * 100) / 100;
  root.classList.toggle('shrunk', k < 1); root.style.setProperty('--k', k);
};
fit(); addEventListener('resize', fit);
}
