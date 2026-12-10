(() => {
    const status = document.getElementById("rincian-request-error");
    if (!status) return;

    const targetsResults = event => event.detail?.ctx?.target?.id === "rincian-results";

    document.body.addEventListener("htmx:before:request", event => {
        if (targetsResults(event)) status.hidden = true;
    });

    document.body.addEventListener("htmx:before:response", event => {
        if (!targetsResults(event)) return;
        const response = event.detail.ctx.response.raw;
        if (response.redirected && new URL(response.url).origin === window.location.origin) {
            event.preventDefault();
            window.location.assign(response.url);
            return;
        }
        status.hidden = response.ok;
    });

    document.body.addEventListener("htmx:error", event => {
        if (targetsResults(event) && event.detail.error?.name !== "AbortError") status.hidden = false;
    });
})();
