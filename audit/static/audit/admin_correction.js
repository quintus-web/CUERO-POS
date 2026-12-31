(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const form = document.querySelector("#content-main form");
    if (!form) return;
    form.addEventListener("submit", function (event) {
      const reason = form.querySelector("[name='correction_reason']");
      if (!reason || !reason.value.trim()) return;
      const heading = document.querySelector("#content h1");
      const record = heading ? heading.textContent.trim() : "this record";
      if (!window.confirm("Confirm correction to " + record + "? The reason and changes will be recorded in the audit log.")) {
        event.preventDefault();
      }
    });
  });
})();
