/* ===== Blogger Management System - Frontend ===== */

const API = {
    async request(url, opts = {}) {
        opts.credentials = 'same-origin';
        opts.headers = opts.headers || {};
        if (opts.body && typeof opts.body === 'object') {
            opts.headers['Content-Type'] = 'application/json';
            opts.body = JSON.stringify(opts.body);
        }
        try {
            const res = await fetch(url, opts);
            const data = await res.json();
            return data;
        } catch (e) {
            return { code: -1, message: e.message };
        }
    },
    get(url) { return this.request(url); },
    post(url, body) { return this.request(url, { method: 'POST', body }); },
    put(url, body) { return this.request(url, { method: 'PUT', body }); },
    del(url) { return this.request(url, { method: 'DELETE' }); }
};

const App = {
    currentUser: null,
    currentPage: 'dashboard',
    currentData: [],
    currentUserRole: '',

    // ===== Menu Config =====
    menuConfig: [
        { section: '概览', items: [
            { id: 'dashboard', label: '仪表盘', icon: '📊' },
        ]},
        { section: '订单管理', items: [
            { id: 'orders', label: '订单管理', icon: '📋' },
            { id: 'customer-payments', label: '客户打款', icon: '💰' },
        ]},
        { section: '博主管理', items: [
            { id: 'bloggers', label: '博主库', icon: '👤' },
            { id: 'blogger-prices', label: '博主底价查询', icon: '🔍' },
        ]},
        { section: '领款管理', items: [
            { id: 'payment-pool', label: '公共领款池', icon: '🏊' },
            { id: 'my-payments', label: '我的领款', icon: '💳' },
        ]},
        { section: '资源库', items: [
            { id: 'xhs-bloggers', label: '小红书总表', icon: '📕', sub: [
                { id: 'xhs-bloggers', label: '穿搭', params: { category: '穿搭' } },
                { id: 'xhs-bloggers', label: 'vlog', params: { category: 'vlog' } },
                { id: 'xhs-bloggers', label: '美妆', params: { category: '美妆' } },
                { id: 'xhs-bloggers', label: '穿搭(男)', params: { category: '穿搭男' } },
                { id: 'xhs-bloggers', label: '母婴', params: { category: '母婴' } },
                { id: 'xhs-bloggers', label: '家居', params: { category: '家居' } },
                { id: 'xhs-bloggers', label: '情侣', params: { category: '情侣' } },
            ]},
            { id: 'douyin-bloggers', label: '抖音总表', icon: '🎵', sub: [
                { id: 'douyin-bloggers', label: '穿搭', params: { category: '穿搭' } },
                { id: 'douyin-bloggers', label: '直播', params: { category: '直播' } },
                { id: 'douyin-bloggers', label: '其他', params: { category: '其他' } },
                { id: 'douyin-bloggers', label: '明星资源', params: { category: '明星资源' } },
                { id: 'douyin-bloggers', label: '媒介评分', params: { category: '媒介评分' } },
            ]},
        ]},
        { section: '其他', items: [
            { id: 'knowledge', label: '知识库', icon: '📚' },
            { id: 'tasks', label: '日常工作', icon: '📝' },
            { id: 'blacklist', label: '恶劣公示', icon: '⚠️' },
            { id: 'messages', label: '消息管理', icon: '🔔' },
            { id: 'users', label: '用户管理', icon: '👥', adminOnly: true },
            { id: 'settings', label: '系统设置', icon: '⚙️' },
        ]},
    ],

    // ===== Init =====
    async init() {
        // Bind login form
        const form = document.getElementById('loginForm');
        if (form) {
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                await App.handleLogin();
            });
        }

        // Check auth
        const res = await API.get('/api/auth/info');
        if (res.code === 0 && res.data) {
            App.currentUser = res.data;
            App.showApp();
        } else {
            App.showLogin();
        }
    },

    showLogin() {
        document.getElementById('loginPage').style.display = 'flex';
        document.getElementById('appPage').style.display = 'none';
    },

    showApp() {
        document.getElementById('loginPage').style.display = 'none';
        document.getElementById('appPage').style.display = 'flex';
        const u = App.currentUser;
        document.getElementById('userName').textContent = u.name || u.username;
        document.getElementById('userRole').textContent = u.role;
        document.getElementById('userAvatar').textContent = (u.name || u.username)[0].toUpperCase();
        App.currentUserRole = u.role;
        App.renderMenu();
        App.navigate('dashboard');
        document.getElementById('headerDate').textContent = new Date().toLocaleDateString('zh-CN', {
            year: 'numeric', month: 'long', day: 'numeric', weekday: 'long'
        });
    },

    async handleLogin() {
        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;
        const errEl = document.getElementById('loginError');
        errEl.classList.remove('show');
        const res = await API.post('/api/auth/login', { username, password });
        if (res.code === 0) {
            App.currentUser = res.data;
            App.showApp();
        } else {
            errEl.textContent = res.message || '登录失败';
            errEl.classList.add('show');
        }
    },

    async logout() {
        await API.post('/api/auth/logout');
        App.currentUser = null;
        App.showLogin();
    },

    // ===== Menu =====
    renderMenu() {
        const nav = document.getElementById('sidebarNav');
        let html = '';
        for (const sec of App.menuConfig) {
            const items = sec.items.filter(it => !it.adminOnly || App.currentUserRole === 'admin');
            if (items.length === 0) continue;
            html += `<div class="nav-section"><div class="nav-section-title">${sec.section}</div>`;
            for (const it of items) {
                html += `<div class="nav-item" onclick="App.navigate('${it.id}', ${it.params ? JSON.stringify(it.params).replace(/"/g,'&quot;') : 'null'})">
                    <span class="nav-icon">${it.icon}</span><span class="nav-label">${it.label}</span>`;
                if (it.sub) {
                    html += `<span style="margin-left:auto;font-size:10px">▼</span></div>
                    <div class="nav-sub" id="sub-${it.id}">`;
                    for (const sub of it.sub) {
                        html += `<div class="nav-item" onclick="App.navigate('${sub.id}', ${JSON.stringify(sub.params).replace(/"/g,'&quot;')})">
                            <span class="nav-icon">•</span><span class="nav-label">${sub.label}</span></div>`;
                    }
                    html += `</div>`;
                } else {
                    html += `</div>`;
                }
            }
            html += `</div>`;
        }
        nav.innerHTML = html;
    },

    // ===== Navigation =====
    navigate(page, params) {
        App.currentPage = page;
        App.currentParams = params || {};
        // Update active menu
        document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
        // Update title
        const titleMap = {
            'dashboard': '仪表盘', 'orders': '订单管理', 'customer-payments': '客户打款',
            'bloggers': '博主库', 'blogger-prices': '博主底价查询',
            'payment-pool': '公共领款池', 'my-payments': '我的领款',
            'xhs-bloggers': '小红书总表', 'douyin-bloggers': '抖音总表',
            'knowledge': '知识库', 'tasks': '日常工作', 'blacklist': '恶劣品牌or博主公示',
            'messages': '消息管理', 'users': '用户管理', 'settings': '系统设置'
        };
        let title = titleMap[page] || page;
        if (params && params.category) title += ` - ${params.category}`;
        document.getElementById('pageTitle').textContent = title;

        const renderers = {
            'dashboard': App.renderDashboard,
            'orders': App.renderOrders,
            'customer-payments': App.renderCustomerPayments,
            'bloggers': App.renderBloggers,
            'blogger-prices': App.renderBloggerPrices,
            'payment-pool': App.renderPaymentPool,
            'my-payments': App.renderMyPayments,
            'xhs-bloggers': () => App.renderPlatformBloggers('xhs'),
            'douyin-bloggers': () => App.renderPlatformBloggers('douyin'),
            'knowledge': App.renderKnowledge,
            'tasks': App.renderTasks,
            'blacklist': App.renderBlacklist,
            'messages': App.renderMessages,
            'users': App.renderUsers,
            'settings': App.renderSettings,
        };
        const fn = renderers[page];
        if (fn) fn();
    },

    toggleSidebar() {
        document.getElementById('sidebar').classList.toggle('collapsed');
        document.querySelector('.main-content').classList.toggle('expanded');
    },

    // ===== Dashboard =====
    async renderDashboard() {
        const body = document.getElementById('pageBody');
        body.innerHTML = `<div class="stat-grid" id="dashStats"><div class="empty-state">加载中...</div></div>`;
        const res = await API.get('/api/dashboard/stats');
        if (res.code !== 0) return;
        const d = res.data;
        const cards = [
            { icon: '📋', color: '#dbeafe', value: d.orders_total, label: '订单总数', sub: `利润 ¥${d.total_profit.toLocaleString()}` },
            { icon: '👤', color: '#d1fae5', value: d.bloggers_total, label: '博主库', sub: `小红书 ${d.xhs_total} | 抖音 ${d.dy_total}` },
            { icon: '🏊', color: '#fef3c7', value: d.pool_available, label: '可领款项', sub: `我的领款 ${d.my_payments} 笔` },
            { icon: '📝', color: '#ede9fe', value: d.tasks_pending, label: '待办任务', sub: `黑名单 ${d.blacklist_count} 条` },
        ];
        let html = `<div class="stat-grid">`;
        for (const c of cards) {
            html += `<div class="stat-card">
                <div class="stat-icon" style="background:${c.color}">${c.icon}</div>
                <div class="stat-value">${c.value}</div>
                <div class="stat-label">${c.label}</div>
                <div class="stat-sub">${c.sub}</div>
            </div>`;
        }
        html += `</div>`;

        // Order status distribution
        const statuses = ['待接收','执行中','执行完成','审核中','完结','已结算'];
        const statusColors = {'待接收':'badge-gray','执行中':'badge-blue','执行完成':'badge-purple','审核中':'badge-yellow','完结':'badge-green','已结算':'badge-orange'};
        html += `<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
            <div class="data-card"><div class="data-toolbar"><h3>订单状态分布</h3></div>
            <div style="padding:16px">`;
        for (const s of statuses) {
            const cnt = d.status_count[s] || 0;
            const pct = d.orders_total ? Math.round(cnt / d.orders_total * 100) : 0;
            html += `<div style="margin-bottom:10px">
                <div style="display:flex;justify-content:space-between;margin-bottom:4px">
                    <span class="badge ${statusColors[s]}">${s}</span>
                    <span style="font-size:13px;color:var(--text-light)">${cnt} 笔 (${pct}%)</span>
                </div>
                <div style="height:6px;background:#f3f4f6;border-radius:3px;overflow:hidden">
                    <div style="height:100%;width:${pct}%;background:var(--primary);border-radius:3px"></div>
                </div></div>`;
        }
        html += `</div></div>`;

        // Quick links
        html += `<div class="data-card"><div class="data-toolbar"><h3>快捷入口</h3></div>
            <div style="padding:16px;display:grid;grid-template-columns:1fr 1fr;gap:10px">
            <div class="stat-card" style="cursor:pointer;padding:16px" onclick="App.navigate('orders')">
                <div class="stat-icon" style="background:#dbeafe">📋</div>
                <div class="stat-label">订单管理</div></div>
            <div class="stat-card" style="cursor:pointer;padding:16px" onclick="App.navigate('bloggers')">
                <div class="stat-icon" style="background:#d1fae5">👤</div>
                <div class="stat-label">博主库</div></div>
            <div class="stat-card" style="cursor:pointer;padding:16px" onclick="App.navigate('payment-pool')">
                <div class="stat-icon" style="background:#fef3c7">🏊</div>
                <div class="stat-label">领款池</div></div>
            <div class="stat-card" style="cursor:pointer;padding:16px" onclick="App.navigate('xhs-bloggers')">
                <div class="stat-icon" style="background:#fee2e2">📕</div>
                <div class="stat-label">小红书总表</div></div>
            <div class="stat-card" style="cursor:pointer;padding:16px" onclick="App.navigate('douyin-bloggers')">
                <div class="stat-icon" style="background:#ede9fe">🎵</div>
                <div class="stat-label">抖音总表</div></div>
            <div class="stat-card" style="cursor:pointer;padding:16px" onclick="App.navigate('blacklist')">
                <div class="stat-icon" style="background:#ffedd5">⚠️</div>
                <div class="stat-label">恶劣公示</div></div>
        </div></div></div>`;

        body.innerHTML = html;
    },

    // ===== Orders =====
    async renderOrders() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('orders', '订单管理', [
            { key: 'order_no', label: '订单编号' },
            { key: 'platform', label: '平台' },
            { key: 'blogger_name', label: '博主' },
            { key: 'brand', label: '品牌' },
            { key: 'product_type', label: '产品' },
            { key: 'content_type', label: '内容类型' },
            { key: 'cost', label: '成本', format: v => `¥${v}` },
            { key: 'quote', label: '报价', format: v => `¥${v}` },
            { key: 'profit', label: '利润', format: v => `<span class="${v>=0?'profit-positive':'profit-negative'}">¥${v}</span>` },
            { key: 'status', label: '状态', format: v => App.statusBadge(v) },
            { key: 'customer', label: '客户' },
            { key: 'created_at', label: '创建时间' },
        ], { addBtn: true, searchable: true, filters: [
            { key: 'status', label: '状态', options: ['待接收','执行中','执行完成','审核中','完结','已结算'] },
            { key: 'platform', label: '平台', options: ['小红书','抖音','微博','B站'] },
        ]});
        App.loadTableData('/api/orders', 'orders');
    },

    // ===== Customer Payments =====
    async renderCustomerPayments() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('customer-payments', '客户打款', [
            { key: 'payment_no', label: '打款编号' },
            { key: 'customer', label: '客户' },
            { key: 'order_no', label: '关联订单' },
            { key: 'amount', label: '金额', format: v => `¥${v.toLocaleString()}` },
            { key: 'payment_date', label: '打款日期' },
            { key: 'method', label: '打款方式' },
            { key: 'status', label: '状态', format: v => App.statusBadge(v) },
            { key: 'remark', label: '备注' },
        ], { addBtn: true, searchable: true });
        App.loadTableData('/api/customer-payments', 'customer-payments');
    },

    // ===== Bloggers =====
    async renderBloggers() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('bloggers', '博主库', [
            { key: 'name', label: '博主名称' },
            { key: 'platform', label: '平台' },
            { key: 'fans_count', label: '粉丝数' },
            { key: 'like_count', label: '赞藏数' },
            { key: 'category', label: '分类' },
            { key: 'price', label: '报价', format: v => `¥${v}` },
            { key: 'cooperation_count', label: '合作次数' },
            { key: 'contact', label: '联系方式' },
            { key: 'homepage_url', label: '主页', format: v => v ? `<a href="${v}" target="_blank" class="btn-link">访问</a>` : '' },
        ], { addBtn: true, searchable: true });
        App.loadTableData('/api/bloggers', 'bloggers');
    },

    // ===== Blogger Prices =====
    async renderBloggerPrices() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('blogger-prices', '博主底价查询', [
            { key: 'blogger_name', label: '博主' },
            { key: 'brand', label: '品牌' },
            { key: 'product_type', label: '产品类型' },
            { key: 'platform', label: '平台' },
            { key: 'min_price', label: '最低价', format: v => `¥${v}` },
            { key: 'max_price', label: '最高价', format: v => `¥${v}` },
            { key: 'base_price', label: '底价', format: v => `<span class="profit-positive">¥${v}</span>` },
            { key: 'remark', label: '备注' },
        ], { addBtn: true, searchable: true });
        App.loadTableData('/api/blogger-prices', 'blogger-prices');
    },

    // ===== Payment Pool =====
    async renderPaymentPool() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('payment-pool', '公共领款池', [
            { key: 'title', label: '款项名称' },
            { key: 'amount', label: '金额', format: v => `¥${v.toLocaleString()}` },
            { key: 'source', label: '来源' },
            { key: 'claim_deadline', label: '领取截止' },
            { key: 'status', label: '状态', format: v => App.statusBadge(v) },
            { key: 'claimed_by', label: '领取人' },
            { key: 'claim_date', label: '领取日期' },
            { key: 'actions', label: '操作', format: (v, row) => row.status === '可领取'
                ? `<button class="btn btn-sm btn-success" onclick="App.claimPayment(${row.id})">领取</button>` : '' },
        ], { addBtn: true });
        App.loadTableData('/api/payment-pool', 'payment-pool');
    },

    async claimPayment(id) {
        const res = await API.post(`/api/payment-pool/${id}/claim`);
        if (res.code === 0) {
            App.toast('领取成功', 'success');
            App.renderPaymentPool();
        } else {
            App.toast(res.message || '领取失败', 'error');
        }
    },

    // ===== My Payments =====
    async renderMyPayments() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('my-payments', '我的领款', [
            { key: 'title', label: '款项名称' },
            { key: 'amount', label: '金额', format: v => `¥${v.toLocaleString()}` },
            { key: 'source', label: '来源' },
            { key: 'claim_date', label: '领取日期' },
            { key: 'status', label: '状态', format: v => App.statusBadge(v) },
            { key: 'claimed_by', label: '领取人' },
            { key: 'remark', label: '备注' },
        ], { searchable: true });
        App.loadTableData('/api/my-payments', 'my-payments');
    },

    // ===== Platform Bloggers (XHS / Douyin) =====
    async renderPlatformBloggers(type) {
        const cat = App.currentParams.category || '';
        const apiUrl = type === 'xhs' ? '/api/xhs-bloggers' : '/api/douyin-bloggers';
        const title = type === 'xhs' ? '小红书总表' : '抖音总表';
        const cats = type === 'xhs'
            ? ['穿搭','vlog','美妆','穿搭男','母婴','家居','情侣']
            : ['穿搭','直播','其他','明星资源','媒介评分'];
        const body = document.getElementById('pageBody');
        let tabsHtml = `<div class="section-tabs">`;
        tabsHtml += `<div class="section-tab ${!cat?'active':''}" onclick="App.navigate('${type==='xhs'?'xhs-bloggers':'douyin-bloggers'}')">全部</div>`;
        for (const c of cats) {
            tabsHtml += `<div class="section-tab ${cat===c?'active':''}" onclick="App.navigate('${type==='xhs'?'xhs-bloggers':'douyin-bloggers'}',{&quot;category&quot;:&quot;${c}&quot;})">${c}</div>`;
        }
        tabsHtml += `</div>`;

        const tableId = type === 'xhs' ? 'xhs-bloggers' : 'douyin-bloggers';
        body.innerHTML = tabsHtml + App.dataTableHTML(tableId, title, [
            { key: 'name', label: '博主名称' },
            { key: 'category', label: '分类' },
            { key: 'age', label: '年龄' },
            { key: 'region', label: '地区' },
            { key: 'style', label: '风格' },
            { key: 'fans_count', label: '粉丝数' },
            { key: 'like_count', label: '赞藏数' },
            { key: 'price', label: '价格', format: v => `¥${v}` },
            { key: 'cooperation_count', label: '合作次数' },
            { key: 'contact', label: '联系方式' },
            { key: 'homepage_url', label: '主页', format: v => v ? `<a href="${v}" target="_blank" class="btn-link">访问</a>` : '' },
        ], { addBtn: true, searchable: true });

        const url = cat ? `${apiUrl}?category=${encodeURIComponent(cat)}` : apiUrl;
        App.loadTableData(url, tableId);
    },

    // ===== Knowledge =====
    async renderKnowledge() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('knowledge', '知识库', [
            { key: 'title', label: '标题' },
            { key: 'category', label: '分类', format: v => App.statusBadge(v) },
            { key: 'tags', label: '标签' },
            { key: 'author', label: '作者' },
            { key: 'views', label: '浏览量' },
            { key: 'created_at', label: '创建时间' },
        ], { addBtn: true, searchable: true });
        App.loadTableData('/api/knowledge', 'knowledge');
    },

    // ===== Tasks =====
    async renderTasks() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('tasks', '日常工作', [
            { key: 'title', label: '任务标题' },
            { key: 'priority', label: '优先级', format: v => {
                const m = {'高':'badge-red','中':'badge-yellow','低':'badge-gray'};
                return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`;
            }},
            { key: 'status', label: '状态', format: v => App.statusBadge(v) },
            { key: 'assignee', label: '负责人' },
            { key: 'due_date', label: '截止日期' },
            { key: 'description', label: '描述' },
            { key: 'created_at', label: '创建时间' },
        ], { addBtn: true, searchable: true });
        App.loadTableData('/api/tasks', 'tasks');
    },

    // ===== Blacklist =====
    async renderBlacklist() {
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('blacklist', '恶劣品牌or博主公示', [
            { key: 'name', label: '名称' },
            { key: 'type', label: '类型', format: v => v === '品牌' ? '<span class="badge badge-red">品牌</span>' : '<span class="badge badge-orange">博主</span>' },
            { key: 'platform', label: '平台' },
            { key: 'reason', label: '原因' },
            { key: 'severity', label: '严重程度', format: v => {
                const m = {'严重':'badge-red','中':'badge-yellow','轻':'badge-gray'};
                return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`;
            }},
            { key: 'date', label: '日期' },
            { key: 'reporter', label: '上报人' },
        ], { addBtn: true, searchable: true });
        App.loadTableData('/api/blacklist', 'blacklist');
    },

    // ===== Messages =====
    async renderMessages() {
        const body = document.getElementById('pageBody');
        body.innerHTML = `<div class="data-card"><div class="data-toolbar"><h3>消息中心</h3></div>
            <div id="msgList" style="padding:8px 0"><div class="empty-state">加载中...</div></div></div>`;
        const res = await API.get('/api/messages');
        if (res.code !== 0) return;
        const list = res.data.list || [];
        if (list.length === 0) {
            document.getElementById('msgList').innerHTML = '<div class="empty-state"><div class="empty-icon">📭</div>暂无消息</div>';
            return;
        }
        let html = '';
        for (const m of list) {
            const typeColors = {'系统':'badge-blue','订单':'badge-green','领款':'badge-yellow','任务':'badge-red'};
            html += `<div style="padding:12px 20px;border-bottom:1px solid #f3f4f6;${m.is_read?'':'background:#f0f7ff'}">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
                    <span class="badge ${typeColors[m.msg_type]||'badge-gray'}">${m.msg_type}</span>
                    <strong style="flex:1;font-size:14px">${m.title}</strong>
                    ${m.is_read ? '' : '<span class="badge badge-red">未读</span>'}
                    <span style="font-size:12px;color:var(--text-lighter)">${m.created_at}</span>
                </div>
                <div style="font-size:13px;color:var(--text-light);padding-left:0">${m.content}</div>
            </div>`;
        }
        document.getElementById('msgList').innerHTML = html;
    },

    // ===== Users =====
    async renderUsers() {
        if (App.currentUserRole !== 'admin') {
            document.getElementById('pageBody').innerHTML = '<div class="empty-state">权限不足</div>';
            return;
        }
        const body = document.getElementById('pageBody');
        body.innerHTML = App.dataTableHTML('users', '用户管理', [
            { key: 'username', label: '用户名' },
            { key: 'name', label: '姓名' },
            { key: 'role', label: '角色', format: v => {
                const m = {'admin':'badge-red','manager':'badge-blue','staff':'badge-gray'};
                return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`;
            }},
            { key: 'phone', label: '手机' },
            { key: 'email', label: '邮箱' },
            { key: 'status', label: '状态', format: v => v === 'active' ? '<span class="badge badge-green">启用</span>' : '<span class="badge badge-red">禁用</span>' },
            { key: 'created_at', label: '创建时间' },
        ], { addBtn: true });
        App.loadTableData('/api/users', 'users');
    },

    // ===== Settings =====
    renderSettings() {
        const u = App.currentUser;
        document.getElementById('pageBody').innerHTML = `
        <div style="max-width:500px;margin:0 auto">
            <div class="data-card">
                <div class="data-toolbar"><h3>个人信息</h3></div>
                <div style="padding:20px">
                    <div class="form-group"><label>用户名</label><input type="text" value="${u.username}" disabled></div>
                    <div class="form-group"><label>姓名</label><input type="text" id="setName" value="${u.name||''}"></div>
                    <div class="form-group"><label>手机</label><input type="text" id="setPhone" value="${u.phone||''}"></div>
                    <div class="form-group"><label>邮箱</label><input type="text" id="setEmail" value="${u.email||''}"></div>
                    <button class="btn btn-primary" onclick="App.saveProfile()">保存</button>
                </div>
            </div>
            <div class="data-card" style="margin-top:16px">
                <div class="data-toolbar"><h3>修改密码</h3></div>
                <div style="padding:20px">
                    <div class="form-group"><label>原密码</label><input type="password" id="oldPwd"></div>
                    <div class="form-group"><label>新密码</label><input type="password" id="newPwd"></div>
                    <div class="form-group"><label>确认密码</label><input type="password" id="confirmPwd"></div>
                    <button class="btn btn-primary" onclick="App.changePassword()">修改密码</button>
                </div>
            </div>
        </div>`;
    },

    async saveProfile() {
        App.toast('个人信息保存功能开发中', 'info');
    },

    async changePassword() {
        const oldPwd = document.getElementById('oldPwd').value;
        const newPwd = document.getElementById('newPwd').value;
        const confirmPwd = document.getElementById('confirmPwd').value;
        if (!oldPwd || !newPwd) return App.toast('请填写完整', 'error');
        if (newPwd !== confirmPwd) return App.toast('两次密码不一致', 'error');
        const res = await API.post('/api/auth/password', { old_password: oldPwd, new_password: newPwd });
        if (res.code === 0) {
            App.toast('密码修改成功', 'success');
            document.getElementById('oldPwd').value = '';
            document.getElementById('newPwd').value = '';
            document.getElementById('confirmPwd').value = '';
        } else {
            App.toast(res.message || '修改失败', 'error');
        }
    },

    // ===== Table Helper =====
    dataTableHTML(id, title, columns, opts = {}) {
        let toolbar = `<div class="data-toolbar">
            <div class="toolbar-left">`;
        if (opts.searchable) {
            toolbar += `<input type="text" id="search-${id}" placeholder="搜索..." style="padding:7px 10px;border:1.5px solid var(--border);border-radius:var(--radius);font-size:13px" onkeyup="if(event.key==='Enter')App.loadTableData(App._lastUrl_${id}||'','${id}')">`;
        }
        if (opts.filters) {
            for (const f of opts.filters) {
                toolbar += `<select id="filter-${f.key}-${id}" style="padding:7px 10px;border:1.5px solid var(--border);border-radius:var(--radius);font-size:13px" onchange="App.loadTableData(App._lastUrl_${id}||'','${id}')">
                    <option value="">${f.label}: 全部</option>`;
                for (const o of f.options) toolbar += `<option value="${o}">${o}</option>`;
                toolbar += `</select>`;
            }
        }
        toolbar += `</div><div class="toolbar-right">`;
        if (opts.addBtn) {
            toolbar += `<button class="btn btn-primary" onclick="App.openAddModal('${id}')">+ 新增</button>`;
        }
        toolbar += `</div></div>`;
        return `<div class="data-card">${toolbar}
            <div class="data-table"><table><thead><tr>
                ${columns.map(c => `<th>${c.label}</th>`).join('')}
                ${opts.addBtn ? '<th>操作</th>' : ''}
            </tr></thead><tbody id="tbody-${id}"><tr><td colspan="${columns.length+1}" class="empty-state">加载中...</td></tr></tbody></table></div>
            <div class="pagination" id="pager-${id}"></div>
        </div>`;
    },

    async loadTableData(url, tableId) {
        App['_lastUrl_' + tableId] = url;
        const searchEl = document.getElementById('search-' + tableId);
        const keyword = searchEl ? searchEl.value.trim() : '';
        let fullUrl = url;
        if (keyword) fullUrl += (fullUrl.includes('?') ? '&' : '?') + 'keyword=' + encodeURIComponent(keyword);

        // Check for filter selects
        document.querySelectorAll(`select[id^="filter-"][id$="-${tableId}"]`).forEach(sel => {
            const key = sel.id.split('-')[1];
            const val = sel.value;
            if (val) fullUrl += (fullUrl.includes('?') ? '&' : '?') + key + '=' + encodeURIComponent(val);
        });

        const res = await API.get(fullUrl);
        if (res.code !== 0) {
            document.getElementById('tbody-' + tableId).innerHTML = `<tr><td colspan="20" class="empty-state">加载失败: ${res.message}</td></tr>`;
            return;
        }
        const list = res.data.list || [];
        App.currentData = list;
        App.currentTableId = tableId;
        const tbody = document.getElementById('tbody-' + tableId);
        if (list.length === 0) {
            tbody.innerHTML = `<tr><td colspan="20" class="empty-state"><div class="empty-icon">📭</div>暂无数据</td></tr>`;
            return;
        }

        // Render table rows using the columns config stored globally (App._cols_<tableId>)
        tbody.innerHTML = list.map((row, idx) => {
            let tds = '';
            const cols = App['_cols_' + tableId] || [];
            for (const c of cols) {
                let val = row[c.key];
                if (c.format) val = c.format(val, row, idx);
                tds += `<td>${val ?? ''}</td>`;
            }
            // Action buttons
            const canEdit = ['orders','customer-payments','bloggers','blogger-prices','payment-pool',
                'knowledge','tasks','blacklist','xhs-bloggers','douyin-bloggers','users'].includes(tableId);
            if (canEdit) {
                tds += `<td style="white-space:nowrap">
                    <button class="btn-link" onclick="App.openEditModal('${tableId}',${idx})">编辑</button>
                    <button class="btn-link danger" onclick="App.deleteRow('${tableId}',${row.id})">删除</button>
                </td>`;
            }
            return `<tr>${tds}</tr>`;
        }).join('');

        // Pagination
        const pager = document.getElementById('pager-' + tableId);
        if (pager && res.data.total > res.data.per_page) {
            const pages = Math.ceil(res.data.total / res.data.per_page);
            let ph = '';
            for (let i = 1; i <= Math.min(pages, 10); i++) {
                ph += `<button class="${i === res.data.page ? 'active' : ''}" onclick="App.loadTableData('${url}${url.includes('?')?'&':'?'}page=${i}','${tableId}')">${i}</button>`;
            }
            pager.innerHTML = `<span style="margin-right:8px;color:var(--text-light)">共 ${res.data.total} 条</span>${ph}`;
        } else if (pager) {
            pager.innerHTML = `<span style="color:var(--text-light)">共 ${res.data.total} 条</span>`;
        }
    },

    // ===== Modal =====
    openModal(title, bodyHtml, footerHtml) {
        document.getElementById('modalTitle').textContent = title;
        document.getElementById('modalBody').innerHTML = bodyHtml;
        document.getElementById('modalFooter').innerHTML = footerHtml ||
            `<button class="btn btn-default" onclick="App.closeModal()">取消</button>
             <button class="btn btn-primary" onclick="App.saveModal()">保存</button>`;
        document.getElementById('modalOverlay').style.display = 'flex';
    },

    closeModal() {
        document.getElementById('modalOverlay').style.display = 'none';
        App._modalTableId = null;
        App._modalEditId = null;
    },

    // ===== Form Configs =====
    formConfigs: {
        'orders': {
            fields: [
                { key: 'order_no', label: '订单编号', type: 'text', placeholder: '留空自动生成' },
                { key: 'platform', label: '平台', type: 'select', options: ['小红书','抖音','微博','B站'] },
                { key: 'blogger_name', label: '博主名称', type: 'text' },
                { key: 'brand', label: '品牌', type: 'text' },
                { key: 'product_type', label: '产品类型', type: 'text' },
                { key: 'content_type', label: '内容类型', type: 'select', options: ['图文','视频','直播'] },
                { key: 'cost', label: '成本', type: 'number' },
                { key: 'quote', label: '报价', type: 'number' },
                { key: 'status', label: '状态', type: 'select', options: ['待接收','执行中','执行完成','审核中','完结','已结算'] },
                { key: 'customer', label: '客户', type: 'text' },
                { key: 'receive_date', label: '接收日期', type: 'date' },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/orders'
        },
        'customer-payments': {
            fields: [
                { key: 'payment_no', label: '打款编号', type: 'text', placeholder: '留空自动生成' },
                { key: 'customer', label: '客户', type: 'text' },
                { key: 'order_no', label: '关联订单', type: 'text' },
                { key: 'amount', label: '金额', type: 'number' },
                { key: 'payment_date', label: '打款日期', type: 'date' },
                { key: 'method', label: '打款方式', type: 'select', options: ['银行转账','支付宝','微信'] },
                { key: 'status', label: '状态', type: 'select', options: ['待打款','已打款','已核销'] },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/customer-payments'
        },
        'bloggers': {
            fields: [
                { key: 'name', label: '博主名称', type: 'text' },
                { key: 'platform', label: '平台', type: 'select', options: ['小红书','抖音','微博','B站'] },
                { key: 'fans_count', label: '粉丝数', type: 'text' },
                { key: 'like_count', label: '赞藏数', type: 'text' },
                { key: 'category', label: '分类', type: 'text' },
                { key: 'price', label: '报价', type: 'number' },
                { key: 'contact', label: '联系方式', type: 'text' },
                { key: 'homepage_url', label: '主页链接', type: 'text', full: true },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/bloggers'
        },
        'blogger-prices': {
            fields: [
                { key: 'blogger_name', label: '博主', type: 'text' },
                { key: 'brand', label: '品牌', type: 'text' },
                { key: 'product_type', label: '产品类型', type: 'text' },
                { key: 'platform', label: '平台', type: 'select', options: ['小红书','抖音','微博','B站'] },
                { key: 'min_price', label: '最低价', type: 'number' },
                { key: 'max_price', label: '最高价', type: 'number' },
                { key: 'base_price', label: '底价', type: 'number' },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/blogger-prices'
        },
        'payment-pool': {
            fields: [
                { key: 'title', label: '款项名称', type: 'text' },
                { key: 'amount', label: '金额', type: 'number' },
                { key: 'source', label: '来源', type: 'text' },
                { key: 'claim_deadline', label: '领取截止', type: 'date' },
                { key: 'status', label: '状态', type: 'select', options: ['可领取','已领取','已过期'] },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/payment-pool'
        },
        'knowledge': {
            fields: [
                { key: 'title', label: '标题', type: 'text' },
                { key: 'category', label: '分类', type: 'select', options: ['平台规则','合作流程','话术模板','案例分析'] },
                { key: 'tags', label: '标签', type: 'text' },
                { key: 'content', label: '内容', type: 'textarea', full: true },
            ],
            api: '/api/knowledge'
        },
        'tasks': {
            fields: [
                { key: 'title', label: '任务标题', type: 'text' },
                { key: 'priority', label: '优先级', type: 'select', options: ['高','中','低'] },
                { key: 'status', label: '状态', type: 'select', options: ['待办','进行中','已完成'] },
                { key: 'assignee', label: '负责人', type: 'text' },
                { key: 'due_date', label: '截止日期', type: 'date' },
                { key: 'description', label: '描述', type: 'textarea', full: true },
            ],
            api: '/api/tasks'
        },
        'blacklist': {
            fields: [
                { key: 'name', label: '名称', type: 'text' },
                { key: 'type', label: '类型', type: 'select', options: ['品牌','博主'] },
                { key: 'platform', label: '平台', type: 'text' },
                { key: 'severity', label: '严重程度', type: 'select', options: ['严重','中','轻'] },
                { key: 'date', label: '日期', type: 'date' },
                { key: 'reporter', label: '上报人', type: 'text' },
                { key: 'reason', label: '原因', type: 'textarea', full: true },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/blacklist'
        },
        'xhs-bloggers': {
            fields: [
                { key: 'name', label: '博主名称', type: 'text' },
                { key: 'category', label: '分类', type: 'select', options: ['穿搭','vlog','美妆','穿搭男','母婴','家居','情侣'] },
                { key: 'age', label: '年龄', type: 'text' },
                { key: 'region', label: '地区', type: 'text' },
                { key: 'style', label: '风格', type: 'text' },
                { key: 'fans_count', label: '粉丝数', type: 'text' },
                { key: 'like_count', label: '赞藏数', type: 'text' },
                { key: 'price', label: '价格', type: 'number' },
                { key: 'contact', label: '联系方式', type: 'text' },
                { key: 'homepage_url', label: '主页链接', type: 'text', full: true },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/xhs-bloggers'
        },
        'douyin-bloggers': {
            fields: [
                { key: 'name', label: '博主名称', type: 'text' },
                { key: 'category', label: '分类', type: 'select', options: ['穿搭','直播','其他','明星资源','媒介评分'] },
                { key: 'age', label: '年龄', type: 'text' },
                { key: 'region', label: '地区', type: 'text' },
                { key: 'style', label: '风格', type: 'text' },
                { key: 'fans_count', label: '粉丝数', type: 'text' },
                { key: 'like_count', label: '赞藏数', type: 'text' },
                { key: 'price', label: '价格', type: 'number' },
                { key: 'contact', label: '联系方式', type: 'text' },
                { key: 'homepage_url', label: '主页链接', type: 'text', full: true },
                { key: 'remark', label: '备注', type: 'textarea', full: true },
            ],
            api: '/api/douyin-bloggers'
        },
        'users': {
            fields: [
                { key: 'username', label: '用户名', type: 'text' },
                { key: 'name', label: '姓名', type: 'text' },
                { key: 'role', label: '角色', type: 'select', options: ['admin','manager','staff'] },
                { key: 'phone', label: '手机', type: 'text' },
                { key: 'email', label: '邮箱', type: 'text' },
                { key: 'status', label: '状态', type: 'select', options: ['active','disabled'] },
                { key: 'password', label: '密码', type: 'text', placeholder: '编辑时留空不修改' },
            ],
            api: '/api/users'
        },
    },

    openAddModal(tableId) {
        const cfg = App.formConfigs[tableId];
        if (!cfg) return;
        let html = '<div class="form-grid">';
        for (const f of cfg.fields) {
            const cls = f.full ? 'form-group full' : 'form-group';
            html += `<div class="${cls}"><label>${f.label}</label>`;
            if (f.type === 'select') {
                html += `<select id="modal-${f.key}"><option value="">请选择</option>`;
                for (const o of f.options) html += `<option value="${o}">${o}</option>`;
                html += `</select>`;
            } else if (f.type === 'textarea') {
                html += `<textarea id="modal-${f.key}" placeholder="${f.placeholder||''}"></textarea>`;
            } else {
                html += `<input type="${f.type}" id="modal-${f.key}" placeholder="${f.placeholder||''}">`;
            }
            html += `</div>`;
        }
        html += '</div>';
        App._modalTableId = tableId;
        App._modalEditId = null;
        App.openModal('新增', html);
    },

    openEditModal(tableId, idx) {
        const cfg = App.formConfigs[tableId];
        if (!cfg) return;
        const row = App.currentData[idx];
        if (!row) return;
        let html = '<div class="form-grid">';
        for (const f of cfg.fields) {
            const cls = f.full ? 'form-group full' : 'form-group';
            html += `<div class="${cls}"><label>${f.label}</label>`;
            const val = row[f.key] ?? '';
            if (f.type === 'select') {
                html += `<select id="modal-${f.key}"><option value="">请选择</option>`;
                for (const o of f.options) html += `<option value="${o}" ${val===o?'selected':''}>${o}</option>`;
                html += `</select>`;
            } else if (f.type === 'textarea') {
                html += `<textarea id="modal-${f.key}">${val}</textarea>`;
            } else {
                html += `<input type="${f.type}" id="modal-${f.key}" value="${val}" placeholder="${f.placeholder||''}">`;
            }
            html += `</div>`;
        }
        html += '</div>';
        App._modalTableId = tableId;
        App._modalEditId = row.id;
        App.openModal('编辑', html);
    },

    async saveModal() {
        const tableId = App._modalTableId;
        const cfg = App.formConfigs[tableId];
        if (!cfg) { App.toast('无法获取表单配置', 'error'); return; }
        const data = {};
        for (const f of cfg.fields) {
            const el = document.getElementById('modal-' + f.key);
            if (el) {
                let val = el.value.trim();
                if (f.type === 'number' && val) val = parseFloat(val);
                if (val !== '') data[f.key] = val;
            }
        }
        const editId = App._modalEditId;
        try {
            let res;
            if (editId) {
                res = await API.put(`${cfg.api}/${editId}`, data);
            } else {
                res = await API.post(cfg.api, data);
            }
            if (res.code === 0) {
                App.toast(editId ? '修改成功' : '新增成功', 'success');
                App.closeModal();
                // Directly reload table data instead of full page re-render
                const lastUrl = App['_lastUrl_' + tableId];
                if (lastUrl && document.getElementById('tbody-' + tableId)) {
                    await App.loadTableData(lastUrl, tableId);
                } else {
                    // Fallback: full page re-render
                    App.navigate(App.currentPage, App.currentParams);
                }
            } else {
                App.toast(res.message || '操作失败', 'error');
            }
        } catch (e) {
            App.toast('保存失败: ' + e.message, 'error');
        }
    },

    async deleteRow(tableId, id) {
        if (!confirm('确认删除？')) return;
        const cfg = App.formConfigs[tableId];
        if (!cfg) return;
        try {
            const res = await API.del(`${cfg.api}/${id}`);
            if (res.code === 0) {
                App.toast('删除成功', 'success');
                const lastUrl = App['_lastUrl_' + tableId];
                if (lastUrl && document.getElementById('tbody-' + tableId)) {
                    await App.loadTableData(lastUrl, tableId);
                } else {
                    App.navigate(App.currentPage, App.currentParams);
                }
            } else {
                App.toast(res.message || '删除失败', 'error');
            }
        } catch (e) {
            App.toast('删除失败: ' + e.message, 'error');
        }
    },

    // ===== Utils =====
    statusBadge(v) {
        if (!v) return '';
        const m = {
            '待接收':'badge-gray','执行中':'badge-blue','执行完成':'badge-purple','审核中':'badge-yellow','完结':'badge-green','已结算':'badge-orange',
            '待打款':'badge-yellow','已打款':'badge-blue','已核销':'badge-green',
            '可领取':'badge-green','已领取':'badge-blue','已过期':'badge-gray',
            '待办':'badge-gray','进行中':'badge-blue','已完成':'badge-green',
            '已领取':'badge-blue','已核销':'badge-green','已退回':'badge-red',
            '平台规则':'badge-blue','合作流程':'badge-green','话术模板':'badge-purple','案例分析':'badge-orange',
        };
        return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`;
    },

    toast(msg, type = 'info') {
        const el = document.getElementById('toast');
        el.textContent = msg;
        el.className = 'toast ' + type;
        el.style.display = 'block';
        clearTimeout(App._toastTimer);
        App._toastTimer = setTimeout(() => { el.style.display = 'none'; }, 3000);
    },
};

// Store column configs for each table
App._cols_orders = [
    { key: 'order_no', label: '订单编号' }, { key: 'platform', label: '平台' },
    { key: 'blogger_name', label: '博主' }, { key: 'brand', label: '品牌' },
    { key: 'product_type', label: '产品' }, { key: 'content_type', label: '内容类型' },
    { key: 'cost', label: '成本', format: v => `¥${v}` }, { key: 'quote', label: '报价', format: v => `¥${v}` },
    { key: 'profit', label: '利润', format: v => `<span class="${v>=0?'profit-positive':'profit-negative'}">¥${v}</span>` },
    { key: 'status', label: '状态', format: v => App.statusBadge(v) },
    { key: 'customer', label: '客户' }, { key: 'created_at', label: '创建时间' },
];
App._cols_customer_payments = [
    { key: 'payment_no', label: '打款编号' }, { key: 'customer', label: '客户' },
    { key: 'order_no', label: '关联订单' }, { key: 'amount', label: '金额', format: v => `¥${v.toLocaleString()}` },
    { key: 'payment_date', label: '打款日期' }, { key: 'method', label: '打款方式' },
    { key: 'status', label: '状态', format: v => App.statusBadge(v) }, { key: 'remark', label: '备注' },
];
App._cols_bloggers = [
    { key: 'name', label: '博主名称' }, { key: 'platform', label: '平台' },
    { key: 'fans_count', label: '粉丝数' }, { key: 'like_count', label: '赞藏数' },
    { key: 'category', label: '分类' }, { key: 'price', label: '报价', format: v => `¥${v}` },
    { key: 'cooperation_count', label: '合作次数' }, { key: 'contact', label: '联系方式' },
    { key: 'homepage_url', label: '主页', format: v => v ? `<a href="${v}" target="_blank" class="btn-link">访问</a>` : '' },
];
App._cols_blogger_prices = [
    { key: 'blogger_name', label: '博主' }, { key: 'brand', label: '品牌' },
    { key: 'product_type', label: '产品类型' }, { key: 'platform', label: '平台' },
    { key: 'min_price', label: '最低价', format: v => `¥${v}` }, { key: 'max_price', label: '最高价', format: v => `¥${v}` },
    { key: 'base_price', label: '底价', format: v => `<span class="profit-positive">¥${v}</span>` },
    { key: 'remark', label: '备注' },
];
App._cols_payment_pool = [
    { key: 'title', label: '款项名称' }, { key: 'amount', label: '金额', format: v => `¥${v.toLocaleString()}` },
    { key: 'source', label: '来源' }, { key: 'claim_deadline', label: '领取截止' },
    { key: 'status', label: '状态', format: v => App.statusBadge(v) }, { key: 'claimed_by', label: '领取人' },
    { key: 'claim_date', label: '领取日期' },
    { key: 'actions', label: '操作', format: (v, row) => row.status === '可领取'
        ? `<button class="btn btn-sm btn-success" onclick="App.claimPayment(${row.id})">领取</button>` : '' },
];
App._cols_my_payments = [
    { key: 'title', label: '款项名称' }, { key: 'amount', label: '金额', format: v => `¥${v.toLocaleString()}` },
    { key: 'source', label: '来源' }, { key: 'claim_date', label: '领取日期' },
    { key: 'status', label: '状态', format: v => App.statusBadge(v) }, { key: 'claimed_by', label: '领取人' },
    { key: 'remark', label: '备注' },
];
App._cols_xhs_bloggers = [
    { key: 'name', label: '博主名称' }, { key: 'category', label: '分类' },
    { key: 'age', label: '年龄' }, { key: 'region', label: '地区' }, { key: 'style', label: '风格' },
    { key: 'fans_count', label: '粉丝数' }, { key: 'like_count', label: '赞藏数' },
    { key: 'price', label: '价格', format: v => `¥${v}` }, { key: 'cooperation_count', label: '合作次数' },
    { key: 'contact', label: '联系方式' },
    { key: 'homepage_url', label: '主页', format: v => v ? `<a href="${v}" target="_blank" class="btn-link">访问</a>` : '' },
];
App._cols_douyin_bloggers = [
    { key: 'name', label: '博主名称' }, { key: 'category', label: '分类' },
    { key: 'age', label: '年龄' }, { key: 'region', label: '地区' }, { key: 'style', label: '风格' },
    { key: 'fans_count', label: '粉丝数' }, { key: 'like_count', label: '赞藏数' },
    { key: 'price', label: '价格', format: v => `¥${v}` }, { key: 'cooperation_count', label: '合作次数' },
    { key: 'contact', label: '联系方式' },
    { key: 'homepage_url', label: '主页', format: v => v ? `<a href="${v}" target="_blank" class="btn-link">访问</a>` : '' },
];
App._cols_knowledge = [
    { key: 'title', label: '标题' }, { key: 'category', label: '分类', format: v => App.statusBadge(v) },
    { key: 'tags', label: '标签' }, { key: 'author', label: '作者' },
    { key: 'views', label: '浏览量' }, { key: 'created_at', label: '创建时间' },
];
App._cols_tasks = [
    { key: 'title', label: '任务标题' },
    { key: 'priority', label: '优先级', format: v => { const m = {'高':'badge-red','中':'badge-yellow','低':'badge-gray'}; return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`; }},
    { key: 'status', label: '状态', format: v => App.statusBadge(v) },
    { key: 'assignee', label: '负责人' }, { key: 'due_date', label: '截止日期' },
    { key: 'description', label: '描述' }, { key: 'created_at', label: '创建时间' },
];
App._cols_blacklist = [
    { key: 'name', label: '名称' },
    { key: 'type', label: '类型', format: v => v === '品牌' ? '<span class="badge badge-red">品牌</span>' : '<span class="badge badge-orange">博主</span>' },
    { key: 'platform', label: '平台' }, { key: 'reason', label: '原因' },
    { key: 'severity', label: '严重程度', format: v => { const m = {'严重':'badge-red','中':'badge-yellow','轻':'badge-gray'}; return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`; }},
    { key: 'date', label: '日期' }, { key: 'reporter', label: '上报人' },
];
App._cols_users = [
    { key: 'username', label: '用户名' }, { key: 'name', label: '姓名' },
    { key: 'role', label: '角色', format: v => { const m = {'admin':'badge-red','manager':'badge-blue','staff':'badge-gray'}; return `<span class="badge ${m[v]||'badge-gray'}">${v}</span>`; }},
    { key: 'phone', label: '手机' }, { key: 'email', label: '邮箱' },
    { key: 'status', label: '状态', format: v => v === 'active' ? '<span class="badge badge-green">启用</span>' : '<span class="badge badge-red">禁用</span>' },
    { key: 'created_at', label: '创建时间' },
];

// Init on load
document.addEventListener('DOMContentLoaded', () => App.init());
