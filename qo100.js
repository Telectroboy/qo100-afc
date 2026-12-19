Plugins.qo100.no_css = true;
Plugins.qo100.init = function () {
    if (document.getElementById('qo100-afc')) return true;
    const badge = document.createElement('div');
    badge.id = 'qo100-afc';
    badge.hidden = true;
    badge.style.cssText = 'position:fixed;left:8px;top:150px;z-index:105;background:#101820ef;color:white;border-left:4px solid #ffc65b;padding:6px 10px;border-radius:4px;font:13px/1.45 monospace;pointer-events:none;white-space:pre-line';
    document.body.appendChild(badge);
    const hz = value => (value >= .005 ? '+' : '') + value.toFixed(2) + ' Hz';
    const active = () => typeof currentprofile !== 'undefined' &&
        currentprofile.sdr_id === '@SDR@' &&
        currentprofile.profile_id === '@PROFILE@';
    async function refresh() {
        badge.hidden = !active();
        if (badge.hidden) return;
        const scale = document.getElementById('openwebrx-scale-container');
        if (scale) badge.style.top = (scale.getBoundingClientRect().bottom + 8) + 'px';
        let label = 'AFC FT8 · 25 ms · données indisponibles';
        let color = '#ffb84d';
        try {
            const response = await fetch('static/plugins/receiver/qo100/state.json?t=' + Date.now(),
                {cache:'no-store',signal:AbortSignal.timeout(2500)});
            const state = await response.json();
            const now = Date.parse(response.headers.get('Date')) || Date.now();
            if (Math.abs(now / 1000 - state.time) < 6) {
                if (state.mode === 'lock') {
                    label = 'AFC FT8 · 25 ms · verrouillé\nDérive ' + hz(state.drift);
                    color = '#63e9a1';
                } else {
                    label = 'AFC FT8 · 25 ms · ' + ({hold:'maintien',predict:'prédiction',
                        catchup:'rattrapage',search:'recherche'}[state.mode] || 'attente');
                }
                label += '\nCorrection ' + hz(state.correction);
                if (state.mode === 'lock') {
                    label += '\nRésidu ' + (Number.isFinite(state.residual) ? hz(state.residual) : '—');
                    if (Number.isFinite(state.velocity)) label += '\nVitesse ' + hz(state.velocity) + '/s';
                }
            }
        } catch (_) {}
        badge.hidden = !active();
        badge.style.borderLeftColor = color;
        badge.textContent = label;
    }
    refresh();
    setInterval(refresh, 600);
    return true;
};
