odoo.define('pasha_budget_management.default_tab', function (require) {
    "use strict";

    // Correct require paths for Odoo 18
    var FormController = require('web.FormController');
    var core = require('web.core');

    FormController.include({
        willStart: function () {
            var self = this;
            return this._super.apply(this, arguments).then(function () {
                // Ensure DOM is ready
                return new Promise(function (resolve) {
                    core.bus.on('DOM_updated', self, function () {
                        self._openDefaultTab();
                        resolve();
                    });
                });
            });
        },

        _openDefaultTab: function () {
            if (this.initialState.context && this.initialState.context.default_open_tab) {
                var tabName = this.initialState.context.default_open_tab;
                var $tab = $('a.nav-link[href="#' + tabName + '"]');
                if ($tab.length) {
                    setTimeout(function () {
                        $tab.tab('show');
                        $(window).trigger('resize');
                    }, 50);
                }
            }
        }
    });
});