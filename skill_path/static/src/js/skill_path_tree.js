/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class SkillPathBoard extends Component {
    static template = "skill_path.SkillPathBoard";
    static props = {
        employeeId: { type: [Number, Boolean], optional: true },
        showPeople: { type: Boolean, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            tree: null,
            people: [],
            employeeId: this.props.employeeId || false,
            error: "",
            reason: "",
            levels: {},
            manual: "",
        });
        onWillStart(() => this.load());
    }

    get quarters() {
        return [0, 1, 2, 3];
    }

    laneNodes(lane) {
        const nodes = [];
        const walk = (category, depth) => {
            nodes.push({ category, depth });
            if (category.open) {
                for (const child of category.children || []) {
                    walk(child, depth + 1);
                }
            }
        };
        for (const category of lane.categories || []) {
            walk(category, 0);
        }
        return nodes;
    }

    async load() {
        this.state.error = "";
        if (this.props.showPeople) {
            this.state.people = await this.orm.call("hr.employee", "skill_path_team", []);
            if (!this.state.employeeId && this.state.people.length) {
                this.state.employeeId = this.state.people[0].id;
            }
        }
        const employeeId = this.state.employeeId || false;
        if (!employeeId && !this.props.showPeople) {
            this.state.tree = null;
            return;
        }
        try {
            this.state.tree = await this.orm.call("hr.employee", "skill_path_tree", [employeeId]);
            if (this.state.tree) {
                this.state.employeeId = this.state.tree.employee.id;
            }
        } catch (error) {
            this.state.tree = null;
            this.state.error = error.data?.message || error.message;
        }
    }

    async onPerson(ev) {
        this.state.employeeId = Number(ev.target.value);
        await this.load();
    }

    onReason(ev) {
        this.state.reason = ev.target.value;
    }

    onManual(ev) {
        this.state.manual = ev.target.value;
    }

    onLevel(skillId, ev) {
        this.state.levels[skillId] = Number(ev.target.value);
    }

    async submitRequest(skill) {
        const levelId = this.state.levels[skill.id];
        if (!levelId) {
            this.state.error = "Choose a level.";
            return;
        }
        try {
            await this.orm.call("hr.employee", "skill_path_request", [skill.id, levelId, this.state.reason]);
            this.state.reason = "";
            await this.load();
        } catch (error) {
            this.state.error = error.data?.message || error.message;
        }
    }

    async submitConfirm(skill) {
        try {
            await this.orm.call("skill.rating", "action_confirm", [[skill.rating_id]]);
            await this.load();
        } catch (error) {
            this.state.error = error.data?.message || error.message;
        }
    }

    async submitRate(skill) {
        const levelId = this.state.levels[skill.id];
        if (!levelId) {
            this.state.error = "Choose a level.";
            return;
        }
        try {
            await this.orm.call("hr.employee", "skill_path_rate", [
                this.state.employeeId,
                skill.id,
                levelId,
                this.state.reason || "Shown in the work.",
            ]);
            this.state.reason = "";
            await this.load();
        } catch (error) {
            this.state.error = error.data?.message || error.message;
        }
    }

    async submitManual() {
        try {
            await this.orm.call("hr.employee", "skill_path_manual", [this.state.employeeId, this.state.manual]);
            this.state.manual = "";
            await this.load();
        } catch (error) {
            this.state.error = error.data?.message || error.message;
        }
    }
}

export class SkillPathTreeWidget extends Component {
    static template = "skill_path.SkillPathTreeWidget";
    static components = { SkillPathBoard };
    static props = { ...standardWidgetProps };

    get employeeId() {
        return this.props.record.resId || false;
    }
}

export class SkillPathAction extends Component {
    static template = "skill_path.SkillPathAction";
    static components = { SkillPathBoard };
    static props = { ...standardActionServiceProps };
}

registry.category("view_widgets").add("skill_path_tree", {
    component: SkillPathTreeWidget,
});

registry.category("actions").add("skill_path_board", SkillPathAction);
