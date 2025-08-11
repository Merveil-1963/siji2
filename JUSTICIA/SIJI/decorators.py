from django.core.exceptions import PermissionDenied

def is_opj(user):
    return user.is_authenticated and user.role == 'opj'

def is_secretaire(user):
    return user.is_authenticated and getattr(user, 'role', None) == 'secretaire'

def is_chef_division(user):
    return user.groups.filter(name='ChefDivision').exists()

def is_chef_prison(user):
    return user.is_authenticated and getattr(user, 'role', None) == 'Chef prison'

def is_police(user):
    return user.groups.filter(name='Police').exists()

def is_dgm(user):
    return user.groups.filter(name='DGM').exists()

def is_magistrat(user):
    return user.groups.filter(name='Magistrat').exists()

def is_greffier(user):
    return user.groups.filter(name='Greffier').exists()

def is_procureur(user):
    return user.groups.filter(name='Procureur').exists()

def is_huissier(user):
    return user.groups.filter(name='Huissier').exists()

def is_avocat(user):
    return user.groups.filter(name='Avocat').exists()

def is_agent_police(user):
    return user.groups.filter(name='AgentPolice').exists() or (hasattr(user, 'role') and user.role and user.role.lower() in ['police', 'agent_police'])

def is_agent_penitentiaire(user):
    return user.groups.filter(name='AgentPenitentiaire').exists()

def is_agent_immigration(user):
    return user.groups.filter(name='AgentImmigration').exists()

def is_agent_douane(user):
    return user.groups.filter(name='AgentDouane').exists()

def is_agent_dgi(user):
    return user.groups.filter(name='AgentDGI').exists()

def is_agent_dgm(user):
    return user.groups.filter(name='AgentDGM').exists() or (hasattr(user, 'role') and user.role and user.role.lower() in ['dgm', 'agent_dgm'])

def is_agent_dgda(user):
    return user.groups.filter(name='AgentDGDA').exists()

def is_agent_dgda_chef(user):
    return user.groups.filter(name='AgentDGDAChef').exists()

def is_agent_dgda_chef_division(user):
    return user.groups.filter(name='AgentDGDAChefDivision').exists()

def is_agent_dgda_chef_parquet(user):
    return user.groups.filter(name='AgentDGDAChefParquet').exists()

def is_agent_dgda_magistrat(user):
    return user.groups.filter(name='AgentDGDAMagistrat').exists()

def is_agent_dgda_greffier(user):
    return user.groups.filter(name='AgentDGDAGreffier').exists()

def is_agent_dgda_huissier(user):
    return user.groups.filter(name='AgentDGDAHuissier').exists()

def is_agent_dgda_avocat(user):
    return user.groups.filter(name='AgentDGDAAvocat').exists()

def is_agent_dgda_agent_police(user):
    return user.groups.filter(name='AgentDGDAAgentPolice').exists()

def is_agent_dgda_agent_penitentiaire(user):
    return user.groups.filter(name='AgentDGDAAgentPenitentiaire').exists()

def is_agent_dgda_agent_immigration(user):
    return user.groups.filter(name='AgentDGDAAgentImmigration').exists()

def is_agent_dgda_agent_douane(user):
    return user.groups.filter(name='AgentDGDAAgentDouane').exists()

def is_agent_dgda_agent_dgi(user):
    return user.groups.filter(name='AgentDGDAAgentDGI').exists()

def is_agent_dgda_agent_dgm(user):
    return user.groups.filter(name='AgentDGDAAgentDGM').exists()

def is_inspecteur_judiciaire(user):
    return user.is_authenticated and (getattr(user, 'role', '').lower() == 'inspecteur' or user.groups.filter(name='Inspecteur').exists()) 

def is_bcs(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'bcs'

def is_csc(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'csc' 