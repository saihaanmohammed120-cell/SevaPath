export const PILOT_PREVIEW_HOST = 'sevapath-git-feat-official-source-pilot-smacher.vercel.app';
export const isPilotPreview = () => typeof window !== 'undefined' &&
  (window.location.hostname === PILOT_PREVIEW_HOST ||
    (process.env.REACT_APP_SEVAPATH_PILOT_BRANCH === '1' && window.location.hostname.endsWith('.vercel.app')) ||
    (window.location.hostname === '127.0.0.1' && process.env.REACT_APP_SEVAPATH_PILOT_LOCAL === '1'));
