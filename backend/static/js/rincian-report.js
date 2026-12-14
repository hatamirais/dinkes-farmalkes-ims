(() => {
    const status = document.getElementById("rincian-request-error");
    if (!status) return;

    const targetsResults = event => event.detail?.ctx?.target?.id === "rincian-results";
    const workspace = document.getElementById("rincian-workspace");
    const paginationState = new WeakMap();
    let scrollRegion;
    let panControls;

    function updatePanControls() {
        if (!scrollRegion || !panControls) return;
        const maxScroll = scrollRegion.scrollWidth - scrollRegion.clientWidth;
        panControls.hidden = maxScroll < 2;
        panControls.querySelector('[data-rincian-pan="-1"]').setAttribute("aria-disabled", scrollRegion.scrollLeft < 1);
        panControls.querySelector('[data-rincian-pan="1"]').setAttribute("aria-disabled", maxScroll - scrollRegion.scrollLeft < 1);
    }

    const resizeObserver = new ResizeObserver(updatePanControls);

    function observeTable() {
        resizeObserver.disconnect();
        scrollRegion = document.getElementById("rincian-table-scroll");
        panControls = workspace.querySelector(".ims-rincian-scroll-actions");
        if (!scrollRegion || !panControls) return;
        scrollRegion.addEventListener("scroll", updatePanControls);
        resizeObserver.observe(scrollRegion);
        resizeObserver.observe(scrollRegion.firstElementChild);
        updatePanControls();
    }

    workspace.addEventListener("click", event => {
        const button = event.target.closest("[data-rincian-pan]");
        if (!button || button.getAttribute("aria-disabled") === "true") return;
        scrollRegion.scrollBy({ left: Number(button.dataset.rincianPan) * scrollRegion.clientWidth / 3 });
    });

    document.body.addEventListener("htmx:before:swap", event => {
        const link = event.target.closest(".ims-rincian-footer a");
        if (targetsResults(event) && link && scrollRegion) {
            paginationState.set(event.detail.ctx, {
                left: scrollRegion.scrollLeft,
                focused: link === document.activeElement,
            });
        }
    });

    document.body.addEventListener("htmx:after:swap", event => {
        if (!targetsResults(event)) return;
        observeTable();
        const previous = paginationState.get(event.detail.ctx);
        if (previous && scrollRegion) scrollRegion.scrollLeft = previous.left;
        if (previous?.focused && document.activeElement === document.body) {
            workspace.querySelector('[aria-current="page"]')?.focus({ preventScroll: true });
        }
    });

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
        if (event.detail?.error?.name === "AbortError") return;
        const reportRequest = event.detail?.ctx
            ? targetsResults(event)
            : workspace.contains(event.target) && event.target.matches('[hx-target="#rincian-results"]');
        if (reportRequest) status.hidden = false;
    });

    observeTable();
})();
