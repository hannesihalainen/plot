import fnmatch

def matches_pattern(name, include, exclude):
    included = any(fnmatch.fnmatchcase(name, pattern) for pattern in include)
    if not included: return False
    
    excluded = any(fnmatch.fnmatchcase(name, pattern) for pattern in exclude)
    return not excluded


def select_matches(name_list, include, exclude):
    return [name for name in name_list if matches_pattern(name, include, exclude)]


