// Sidebar toggle for mobile
document.addEventListener("DOMContentLoaded", function () {
    var toggle = document.getElementById("sidebarToggle");
    var sidebar = document.querySelector(".sidebar");
    if (toggle && sidebar) {
        toggle.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
    }
});

// Dynamic line-item editor for sales / purchases
function initLineItems() {
    var table = document.getElementById("lineItems");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var items = window.SWIFTBOOK_ITEMS || [];

    function itemOptions(selectedId) {
        var html = '<option value="">-- Select item --</option>';
        items.forEach(function (it) {
            var sel = String(it.id) === String(selectedId) ? " selected" : "";
            html +=
                '<option value="' +
                it.id +
                '" data-price="' +
                it.unit_price +
                '" data-tax="' +
                it.tax_rate +
                '"' +
                sel +
                ">" +
                it.name +
                "</option>";
        });
        return html;
    }

    function addRow() {
        var tr = document.createElement("tr");
        tr.innerHTML =
            '<td><select name="item_id" class="form-select form-select-sm item-select">' +
            itemOptions("") +
            "</select></td>" +
            '<td><input type="number" name="quantity" class="form-control form-control-sm text-end qty" min="1" value="1"></td>' +
            '<td><input type="number" step="0.01" name="unit_price" class="form-control form-control-sm text-end price" value="0"></td>' +
            '<td><input type="number" step="0.01" name="tax_rate" class="form-control form-control-sm text-end tax" value="0"></td>' +
            '<td class="text-end line-total">0.00</td>' +
            '<td class="text-end"><button type="button" class="btn btn-sm btn-outline-danger remove-row"><i class="bi bi-x-lg"></i></button></td>';
        tbody.appendChild(tr);
        recalc();
    }

    function recalc() {
        var subtotal = 0;
        var taxtotal = 0;
        tbody.querySelectorAll("tr").forEach(function (tr) {
            var qty = parseFloat(tr.querySelector(".qty").value) || 0;
            var price = parseFloat(tr.querySelector(".price").value) || 0;
            var tax = parseFloat(tr.querySelector(".tax").value) || 0;
            var lineSub = qty * price;
            var lineTax = (lineSub * tax) / 100.0;
            subtotal += lineSub;
            taxtotal += lineTax;
            tr.querySelector(".line-total").textContent = (lineSub + lineTax).toFixed(2);
        });
        document.getElementById("subtotal").textContent = subtotal.toFixed(2);
        document.getElementById("taxtotal").textContent = taxtotal.toFixed(2);
        document.getElementById("grandtotal").textContent = (subtotal + taxtotal).toFixed(2);
    }

    tbody.addEventListener("change", function (e) {
        if (e.target.classList.contains("item-select")) {
            var opt = e.target.selectedOptions[0];
            var tr = e.target.closest("tr");
            if (opt && opt.dataset.price !== undefined) {
                tr.querySelector(".price").value = opt.dataset.price || 0;
                tr.querySelector(".tax").value = opt.dataset.tax || 0;
            }
        }
        recalc();
    });

    tbody.addEventListener("input", recalc);

    tbody.addEventListener("click", function (e) {
        var btn = e.target.closest(".remove-row");
        if (btn) {
            btn.closest("tr").remove();
            recalc();
        }
    });

    var addBtn = document.getElementById("addRow");
    if (addBtn) addBtn.addEventListener("click", addRow);

    // start with one row
    addRow();

    // prevent submitting with no valid item rows
    var form = document.getElementById("saleForm");
    if (form) {
        form.addEventListener("submit", function (e) {
            var hasItem = false;
            tbody.querySelectorAll(".item-select").forEach(function (sel) {
                if (sel.value) hasItem = true;
            });
            if (!hasItem) {
                e.preventDefault();
                alert("Please add at least one line item.");
            }
        });
    }
}
