// SMB Chatbot — Frontend Chat Widget
(function() {
    const API_BASE = window.SMB_CHAT_API || '';
    let sessionId = localStorage.getItem('smb_chat_session') || null;
    let chatOpen = false;

    // Load config
    fetch(API_BASE + '/api/config')
        .then(r => r.json())
        .then(cfg => {
            document.documentElement.style.setProperty('--primary', cfg.primary_color);
            document.documentElement.style.setProperty('--msg-user', cfg.primary_color);
            const hdr = document.querySelector('.header-text');
            if (hdr) hdr.textContent = cfg.header_text;
            const input = document.getElementById('chatInput');
            if (input) input.placeholder = cfg.placeholder;
        }).catch(() => {});

    window.toggleChat = function() {
        const w = document.getElementById('chatWindow');
        const t = document.getElementById('chatToggle');
        chatOpen = !chatOpen;
        w.classList.toggle('open', chatOpen);
        t.style.display = chatOpen ? 'none' : 'flex';
        if (chatOpen) document.getElementById('chatInput').focus();
    };

    window.sendMessage = function() {
        const input = document.getElementById('chatInput');
        const text = input.value.trim();
        if (!text) return;

        appendMessage('user', text);
        input.value = '';

        showTyping(true);

        fetch(API_BASE + '/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, session_id: sessionId })
        })
        .then(r => r.json())
        .then(data => {
            showTyping(false);
            sessionId = data.session_id;
            localStorage.setItem('smb_chat_session', sessionId);
            appendMessage('bot', data.reply);
        })
        .catch(() => {
            showTyping(false);
            appendMessage('bot', 'Sorry, something went wrong. Please try again.');
        });
    };

    function appendMessage(role, text) {
        const container = document.getElementById('chatMessages');
        const div = document.createElement('div');
        div.className = `message ${role}-message`;

        const bubble = document.createElement('div');
        bubble.className = 'message-bubble';
        bubble.textContent = text;

        const time = document.createElement('div');
        time.className = 'message-time';
        time.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        div.appendChild(bubble);
        div.appendChild(time);

        if (role === 'user') {
            const receipt = document.createElement('div');
            receipt.className = 'read-receipt';
            receipt.textContent = '✓ Sent';
            div.appendChild(receipt);
            // Update to "read" after bot replies
            setTimeout(() => { receipt.textContent = '✓✓ Read'; }, 2000);
        }

        container.appendChild(div);
        container.scrollTop = container.scrollHeight;
    }

    function showTyping(show) {
        document.getElementById('typingIndicator').style.display = show ? 'flex' : 'none';
    }
})();
