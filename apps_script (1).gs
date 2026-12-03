// MardAan backend. Paste in your Google Sheet: Extensions -> Apps Script.
// The "Orders" and "Users" tabs are created automatically on first use.
// After pasting: Deploy -> Manage deployments -> pencil icon -> Version: New version -> Deploy.

var HEADERS = {
  Orders: ["Time", "OrderID", "Name", "Phone", "City", "Address", "Items", "Total",
           "Payment", "Customization", "Notes", "Email", "Status"],
  Users: ["Created", "Email", "Name", "Phone", "City", "Address", "PassHash", "Photo", "Updated"]
};

function sheet_(name) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(HEADERS[name]);
    sh.setFrozenRows(1);
  }
  return sh;
}
function now_() {
  return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), "yyyy-MM-dd HH:mm");
}
function out_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
function txt_(v) { return String(v === undefined || v === null ? "" : v).replace(/^'/, ""); }
function findUser_(email) {
  var sh = sheet_("Users");
  var v = sh.getDataRange().getValues();
  for (var i = 1; i < v.length; i++) {
    if (String(v[i][1]).toLowerCase() === String(email).toLowerCase()) return {sh: sh, row: i + 1, vals: v[i]};
  }
  return null;
}
function userOut_(v) {
  return {email: v[1], name: v[2], phone: txt_(v[3]), city: v[4], address: v[5], photo: v[7]};
}
function auth_(d) {
  var u = findUser_(d.email);
  if (!u || String(u.vals[6]) !== String(d.passhash)) return null;
  return u;
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var d = JSON.parse(e.postData.contents);
    var a = d.action || "order";

    if (a === "order") {
      sheet_("Orders").appendRow([now_(), d.order_id, d.name, d.phone, d.city, d.address, d.items,
                                  d.total, d.payment, d.customization, d.notes, d.email, "New"]);
      return out_({ok: true});
    }
    if (a === "register") {
      if (findUser_(d.email)) return out_({ok: false, error: "exists"});
      sheet_("Users").appendRow([now_(), d.email, d.name, d.phone, "", "", d.passhash, "", now_()]);
      return out_({ok: true, user: {email: d.email, name: txt_(d.name), phone: txt_(d.phone), city: "", address: "", photo: ""}});
    }
    if (a === "login") {
      var u = auth_(d);
      return u ? out_({ok: true, user: userOut_(u.vals)}) : out_({ok: false, error: "bad"});
    }
    if (a === "update_profile") {
      var u2 = auth_(d);
      if (!u2) return out_({ok: false, error: "bad"});
      u2.sh.getRange(u2.row, 3, 1, 4).setValues([[d.name, d.phone, d.city, d.address]]);
      u2.sh.getRange(u2.row, 8, 1, 2).setValues([[d.photo || "", now_()]]);
      return out_({ok: true});
    }
    if (a === "change_password") {
      var u3 = auth_(d);
      if (!u3) return out_({ok: false, error: "bad"});
      u3.sh.getRange(u3.row, 7).setValue(d.newhash);
      return out_({ok: true});
    }
    if (a === "my_orders") {
      if (!auth_(d)) return out_({ok: false, error: "bad"});
      var v = sheet_("Orders").getDataRange().getValues(), rows = [];
      for (var i = v.length - 1; i >= 1 && rows.length < 20; i--) {
        if (String(v[i][11]).toLowerCase() === String(d.email).toLowerCase()) {
          rows.push({time: v[i][0], order_id: v[i][1], items: v[i][6], total: v[i][7], status: v[i][12]});
        }
      }
      return out_({ok: true, orders: rows});
    }
    return out_({ok: false, error: "unknown action"});
  } catch (err) {
    return out_({ok: false, error: String(err)});
  } finally {
    lock.releaseLock();
  }
}
