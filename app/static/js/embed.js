// SMB Chatbot — Embeddable Widget Loader
// Drop this into any website: <script src="https://your-server.com/embed.js"></script>
(function() {
    var host = document.currentScript.src.replace(/\/embed\.js.*$/, '');
    var iframe = document.createElement('iframe');
    iframe.src = host + '/';
    iframe.style.cssText = 'position:fixed;bottom:0;right:0;width:420px;height:600px;border:none;z-index:99999;background:transparent;';
    iframe.allow = 'clipboard-write';
    document.body.appendChild(iframe);
})();
