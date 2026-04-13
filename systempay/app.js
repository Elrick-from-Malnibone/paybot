const tg = window.Telegram.WebApp;
tg.expand();
tg.ready();

const API_URL = 'амени API_URL на свой';

// SVG-иконки в неоновом стиле
const icons = {
    manual: `<svg viewBox="0 0 24 24" fill="none" stroke="#0af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
    script: `<svg viewBox="0 0 24 24" fill="none" stroke="#0af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/><line x1="12" y1="12" x2="12" y2="22"/></svg>`,
    video: `<svg viewBox="0 0 24 24" fill="none" stroke="#0af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="2"/><polygon points="10 10 16 12 10 14 10 10"/></svg>`,
    software: `<svg viewBox="0 0 24 24" fill="none" stroke="#0af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/><polyline points="6 8 10 12 6 16"/><polyline points="18 8 14 12 18 16"/></svg>`,
    audio: `<svg viewBox="0 0 24 24" fill="none" stroke="#0af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9v6h4l5 5V4L7 9H3z"/><polygon points="16 9 18 9 18 15 16 15"/><polygon points="19 10 21 10 21 14 19 14"/></svg>`,
    default: `<svg viewBox="0 0 24 24" fill="none" stroke="#0af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2" ry="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/></svg>`
};

function getIcon(name) {
    const lower = name.toLowerCase();
    if (lower.includes('мануал') || lower.includes('книга') || lower.includes('руководство')) return icons.manual;
    if (lower.includes('скрипт') || lower.includes('код') || lower.includes('программа')) return icons.script;
    if (lower.includes('видео') || lower.includes('курс')) return icons.video;
    if (lower.includes('софт') || lower.includes('приложение')) return icons.software;
    if (lower.includes('аудио') || lower.includes('музыка')) return icons.audio;
    return icons.default;
}

async function loadData() {
    try {
        const [productsRes, donateRes] = await Promise.all([
            fetch(`${API_URL}/products`),
            fetch(`${API_URL}/donate`)
        ]);
        const products = await productsRes.json();
        const donate = await donateRes.json();
        render(products, donate);
    } catch (error) {
        document.getElementById('app').innerHTML = '<div class="empty-state">⚠️ Сбой соединения</div>';
    }
}

function render(products, donate) {
    let html = `
        <div class="header">
            <h1>SYSTEM SHOP</h1>
            <p>цифровые товары</p>
        </div>
    `;

    if (products && products.length > 0) {
        html += `<div class="products-grid">`;
        products.forEach(p => {
            const icon = getIcon(p.name);
            html += `
                <div class="product-card" data-id="${p.id}" data-name="${escapeHtml(p.name)}" data-price="${p.price}">
                    <div class="product-icon">${icon}</div>
                    <div class="product-info">
                        <div class="product-name">${escapeHtml(p.name)}</div>
                        <div class="product-price">⭐ ${p.price}</div>
                    </div>
                    <button class="buy-btn">КУПИТЬ</button>
                </div>
            `;
        });
        html += `</div>`;
    } else {
        html += `<div class="empty-state">📡 Нет активных товаров</div>`;
    }

    document.getElementById('app').innerHTML = html;

    // Обработчики товаров
    document.querySelectorAll('.product-card').forEach(card => {
        const btn = card.querySelector('.buy-btn');
        const id = card.dataset.id;
        const name = card.dataset.name;
        const price = parseInt(card.dataset.price);
        
        btn.addEventListener('click', async (e) => {
            e.stopPropagation();
            
            try {
                const response = await fetch(`${API_URL}/create_invoice`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        product_id: id,
                        user_id: tg.initDataUnsafe?.user?.id || 0,
                        amount: price,
                        title: name
                    })
                });
                
                const data = await response.json();
                
                if (data.ok && data.invoice_link) {
                    tg.openInvoice(data.invoice_link);
                } else {
                    console.error('Ошибка:', data.error);
                }
            } catch (error) {
                console.error('Ошибка соединения:', error);
            }
        });
    });

    // Донат — плавающий блок
    if (donate && donate.name) {
        const donateHtml = `
            <div class="donate-float">
                <div class="donate-block">
                    <span class="donate-title">⚡ ${escapeHtml(donate.name)}</span>
                    <button class="donate-btn" id="donateBtn">ПОДДЕРЖАТЬ</button>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', donateHtml);
        
        document.getElementById('donateBtn').addEventListener('click', async () => {
            try {
                const response = await fetch(`${API_URL}/create_invoice`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        type: 'donate',
                        user_id: tg.initDataUnsafe?.user?.id || 0,
                        title: donate.name,
                        thank_you: donate.thank_you
                    })
                });
                const data = await response.json();
                if (data.ok && data.invoice_link) {
                    tg.openInvoice(data.invoice_link);
                } else {
                    console.error('Ошибка:', data.error);
                }
            } catch (error) {
                console.error('Ошибка:', error);
            }
        });
    }
}

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/[&<>]/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;'})[m]);
}

loadData();