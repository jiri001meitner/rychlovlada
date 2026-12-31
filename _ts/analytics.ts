// Měření návštěvnosti: vlastní Matomo bez cookies, jen na ostré doméně (náhled se neměří).

interface Window {
  _paq?: string[][];
}

(() => {
  const host = 'https://m1.itislove.cz/';
  if (window.location.origin !== 'https://rychlovlada.cz') return;
  (window._paq ??= []).push(
    ['disableCookies'],
    ['setTrackerUrl', `${host}t`],
    ['setSiteId', '9'],
    ['trackPageView'],
    ['enableLinkTracking'],
  );
  const script = document.createElement('script');
  script.async = true;
  script.src = `${host}m.js`;
  document.head.append(script);
})();
