// Hỏi lại trước khi xoá; chỉ hiện ô lựa chọn khi kiểu là "Danh sách chọn".
document.querySelectorAll("form[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
document.querySelectorAll(".type-select").forEach((select) => {
  const options = select.parentElement.querySelector("textarea");
  const sync = () => { options.hidden = select.value !== "select"; };
  select.addEventListener("change", sync);
  sync();
});
