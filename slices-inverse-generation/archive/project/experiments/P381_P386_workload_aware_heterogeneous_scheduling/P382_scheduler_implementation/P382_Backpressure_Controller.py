"""External input remains queued, while resident work consumes credits."""


def allowed(policy,age,wip,pressure,credit,new_cost,residents,cores,has_continuation,age_enabled):
    if wip>=residents:
        return False,"resident_cap"
    if policy=="B1" and wip>=max(2,cores):
        return False,"fixed_count"
    if policy in {"B7","A1","A2","A3","A5","A6"}:
        if pressure+new_cost>credit and wip>0:
            if age_enabled and age>=5:
                return True,"age_override"
            if not has_continuation and wip<cores:
                return True,"avoid_wholly_idle_slot"
            return False,"downstream_credit"
    return True,"admitted"
