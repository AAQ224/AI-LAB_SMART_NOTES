const root = document.documentElement;
function preference(key, value) {
    try {
        if (value !== undefined) localStorage.setItem(key, value);
        return localStorage.getItem(key);
    } catch { return value; }
}
root.dataset.theme = preference('theme') || 'system';
root.dataset.layout = preference('layout') || 'grid';
const systemTheme = matchMedia('(prefers-color-scheme: dark)');
function followSystem() {
    root.classList.toggle('night', systemTheme.matches);
}
systemTheme.onchange = followSystem;
followSystem();
root.classList.add('js');
