Plugins.qo100.no_css = true;
Plugins.qo100.init = function () {
    if (document.getElementById('qo100-afc')) return true;
    const key = 'qo100.indicator.@PROFILE@';
    let visible = true;
    try { visible = localStorage.getItem(key) !== 'off'; } catch (_) {}

    const active = () => typeof currentprofile !== 'undefined' &&
        currentprofile.sdr_id === '@SDR@' && currentprofile.profile_id === '@PROFILE@';
    const button = document.createElement('button');
    button.type = 'button';
    button.id = 'qo100-toggle';
    button.textContent = 'AFC';
    button.style.cssText = 'flex:0 0 46px;cursor:pointer;margin-left:4px;padding:3px;border:1px solid #76929d;border-radius:4px;font:bold 12px system-ui;';
    const badge = document.createElement('div');
    badge.id = 'qo100-afc';
    badge.hidden = true;
    badge.style.cssText = 'position:fixed;left:8px;top:150px;z-index:105;background:#101820ef;color:white;border-left:4px solid #ffc65b;padding:7px 10px;border-radius:5px;font:13px/1.5 monospace;pointer-events:none;white-space:pre-line';
    const close = document.createElement('button');
    close.type = 'button';
    close.setAttribute('aria-label', 'Masquer l’indicateur AFC');
    close.textContent = '×';
    close.style.cssText = 'pointer-events:auto;cursor:pointer;float:right;margin:-3px -6px 0 8px;padding:0;width:28px;height:26px;background:#ffffff16;border:none;border-radius:4px;color:white;font:20px/24px system-ui';
    const text = document.createElement('span');
    text.textContent = 'AFC · connexion…';
    badge.append(close,text);
    document.body.appendChild(badge);
    let row, select, previous;
    function layout() {
        const input = document.getElementById('openwebrx-sdr-profiles-listbox');
        const on = active() && !!input;
        if (row && (!on || input !== select)) {
            button.remove();
            row.style.display = previous.display;
            row.style.alignItems = previous.align;
            select.style.flex = previous.flex;
            select.style.minWidth = previous.min;
            row = null;
        }
        if (on && !row) {
            select = input;
            row = input.parentElement;
            previous = {display:row.style.display,align:row.style.alignItems,
                flex:input.style.flex,min:input.style.minWidth};
            row.style.display = 'flex';
            row.style.alignItems = 'center';
            input.style.flex = '1 1 0%';
            input.style.minWidth = '0';
            row.appendChild(button);
        }
        button.title = (visible ? 'Masquer' : 'Afficher') + ' l’indicateur AFC';
        button.setAttribute('aria-label',button.title);
        button.setAttribute('aria-pressed',String(visible));
        button.style.background = visible ? '#81e5c1' : '#203640';
        button.style.color = visible ? '#08251c' : '#fff';
        badge.hidden = !on || !visible;
        const scale = document.getElementById('openwebrx-scale-container');
        if (scale) badge.style.top = (scale.getBoundingClientRect().bottom + 8) + 'px';
    }
    function toggle() {
        visible = !visible;
        try { localStorage.setItem(key, visible ? 'on' : 'off'); } catch (_) {}
        if (visible) text.textContent = 'AFC · connexion…';
        refresh();
    }
    button.onclick = close.onclick = toggle;
    const hz = value => (value >= .005 ? '+' : '') + value.toFixed(2) + ' Hz';
    let busy = false;
    async function refresh() {
        layout();
        if (badge.hidden || busy) return;
        busy = true;
        let label = 'AFC · données indisponibles';
        let color = '#ffbf69';
        try {
            const response = await fetch('static/plugins/receiver/qo100/state.json?t=' + Date.now(),
                {cache:'no-store',signal:AbortSignal.timeout(2500)});
            const state = await response.json();
            const now = Date.parse(response.headers.get('Date')) || Date.now();
            if (Math.abs(now / 1000 - state.time) < 6) {
                const lock = state.mode === 'lock';
                const title = {lock:'verrouillée',hold:'maintien',predict:'prédiction',
                    catchup:'rattrapage',search:'recherche'};
                label = 'AFC · ' + (title[state.mode] || 'attente');
                if (state.thermal === 'search') label += '\nRecherche des balises';
                if (state.thermal === 'warming') label += '\nRéchauffement estimé';
                if (state.thermal === 'stable') label += '\nSuivi fin FT8 · stable';
                if (lock) {
                    if (state.thermal !== 'warming') color = '#63e9a1';
                    label += '\nDérive ' + hz(state.drift);
                }
                label += '\nCorrection ' + hz(state.correction);
                if (lock) {
                    label += '\nRésidu ' + (Number.isFinite(state.residual) ? hz(state.residual) : '—');
                    if (Number.isFinite(state.slope_5s)) label += '\nPente 5 s ' + hz(state.slope_5s) + '/s';
                    else if (Number.isFinite(state.velocity)) label += '\nVitesse ' + hz(state.velocity) + '/s';
                    if (state.thermal === 'warming') label += '\nStabilité ' + state.stable_seconds + ' / 30 s';
                }
            }
        } catch (_) {}
        busy = false;
        badge.hidden = !active() || !visible;
        badge.style.borderLeftColor = color;
        text.textContent = label;
    }
    refresh();
    setInterval(refresh,600);
    return true;
};
