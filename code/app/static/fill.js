// Form điền văn bản: ô soạn thảo, bảng thêm/bớt dòng, gửi và tải file về.
(function () {
  "use strict";
  const form = document.getElementById("fill");
  const status = document.getElementById("status");
  const editors = new Map();
  let dirty = false;

  // Ô đoạn văn dài: chỉ đậm, nghiêng, gạch đầu dòng. Định dạng dán vào khác đều bị bỏ.
  const Delta = Quill.import("delta");
  form.querySelectorAll('.field[data-type="richtext"]').forEach((field) => {
    const holder = field.querySelector(".editor");
    const quill = new Quill(holder, {
      theme: "snow",
      formats: ["bold", "italic", "list"],
      modules: { toolbar: [["bold", "italic"], [{ list: "bullet" }]] },
    });
    // Danh sách đánh số dán từ Word -> gạch đầu dòng.
    quill.clipboard.addMatcher(Node.ELEMENT_NODE, (node, delta) => {
      if (!delta.ops.some((op) => op.attributes && op.attributes.list)) return delta;
      return new Delta(delta.ops.map((op) =>
        op.attributes && op.attributes.list
          ? { ...op, attributes: { ...op.attributes, list: "bullet" } }
          : op));
    });
    quill.root.setAttribute("aria-label", holder.dataset.label);
    quill.on("text-change", (_d, _o, source) => { if (source === "user") dirty = true; });
    editors.set(field.dataset.name, quill);
  });

  // Bảng
  function renumber(body) {
    body.querySelectorAll("tr").forEach((tr, i) => { tr.querySelector(".stt").textContent = i + 1; });
  }
  form.querySelectorAll('.field[data-type="table"]').forEach((field) => {
    const body = field.querySelector("tbody");
    const template = field.querySelector("template");
    const addRow = () => {
      body.appendChild(template.content.cloneNode(true));
      renumber(body);
    };
    field.querySelector(".add").addEventListener("click", () => {
      addRow();
      const input = body.lastElementChild.querySelector("input, select");
      if (input) input.focus();
    });
    body.addEventListener("click", (event) => {
      if (!event.target.classList.contains("remove")) return;
      event.target.closest("tr").remove();
      renumber(body);
      clearErrors();
    });
    addRow();
  });

  form.addEventListener("input", () => { dirty = true; });
  // Enter trong ô một dòng không tự gửi form.
  form.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && event.target.tagName === "INPUT") event.preventDefault();
  });
  window.addEventListener("beforeunload", (event) => { if (dirty) event.preventDefault(); });

  function readValue(input) {
    // Ô ngày gõ dở (vd. thiếu năm) trả về chuỗi rỗng: gửi dấu hiệu sai để được nhắc.
    if (input.validity && input.validity.badInput) return "?";
    return input.value;
  }

  function collect() {
    const values = {};
    form.querySelectorAll(".field").forEach((field) => {
      const { name, type } = field.dataset;
      if (type === "richtext") {
        values[name] = editors.get(name).getContents();
      } else if (type === "table") {
        values[name] = Array.from(field.querySelectorAll("tbody tr"), (tr) => {
          const row = {};
          tr.querySelectorAll("td[data-column]").forEach((td) => {
            row[td.dataset.column] = readValue(td.querySelector("input, select"));
          });
          return row;
        });
      } else {
        values[name] = readValue(field.querySelector("input, select"));
      }
    });
    return values;
  }

  function clearErrors() {
    form.querySelectorAll(".invalid").forEach((el) => el.classList.remove("invalid"));
    form.querySelectorAll("p.error").forEach((el) => { el.hidden = true; el.textContent = ""; });
  }

  function showErrors(errors) {
    let first = null;
    Object.entries(errors).forEach(([key, message]) => {
      const [name, row, column] = key.split(".");
      const field = form.querySelector(`.field[data-name="${name}"]`);
      if (!field) return;
      let target = field;
      if (column !== undefined) {
        const tr = field.querySelectorAll("tbody tr")[Number(row)];
        target = tr && tr.querySelector(`td[data-column="${column}"]`);
      }
      if (target) target.classList.add("invalid");
      const box = field.querySelector("p.error");
      box.hidden = false;
      box.textContent += (box.textContent ? " " : "") + message;
      first = first || field;
    });
    if (first) first.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function fileName(response) {
    const header = response.headers.get("Content-Disposition") || "";
    const match = header.match(/filename\*=UTF-8''([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "van-ban.docx";
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors();
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    status.className = "";
    status.textContent = "Đang tạo…";
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(collect()),
      });
      if (response.ok) {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(await response.blob());
        link.download = fileName(response);
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 60000);
        dirty = false;
        status.className = "ok";
        status.textContent = "Đã tạo xong: " + link.download;
        return;
      }
      const body = await response.json().catch(() => ({}));
      status.className = "bad";
      if (body.errors) {
        showErrors(body.errors);
        status.textContent = "Còn chỗ cần sửa, xem các ô được đánh dấu đỏ.";
      } else {
        status.textContent = body.detail || "Có lỗi xảy ra, hãy thử lại.";
      }
    } catch (error) {
      status.className = "bad";
      status.textContent = "Không kết nối được máy chủ. Nội dung vẫn còn trên trang, hãy thử lại.";
    } finally {
      button.disabled = false;
    }
  });
})();
