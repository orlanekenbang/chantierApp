def seed_data():
    from models.user import User, Role, Permission, Company
    from extensions import db

    try:
        count = db.session.execute(db.select(Role)).scalars().all()
        if len(count) > 0:
            return
    except:
        return

    # Roles
    roles_data = [
        ('Administrateur', 'Accès complet à toutes les fonctionnalités'),
        ('Ingénieur', 'Gestion technique des projets'),
        ('Architecte', 'Conception et plans architecturaux'),
        ('Conducteur travaux', 'Suivi et coordination des travaux'),
        ('Chef de chantier', 'Supervision quotidienne du chantier'),
        ('Technicien', 'Interventions techniques spécialisées'),
        ('Client', 'Consultation et suivi du projet'),
        ('Ouvrier', 'Exécution des travaux'),
        ('Maçon', 'Travaux de maçonnerie'),
        ('Électricien', 'Installations électriques'),
        ('Plombier', 'Installations sanitaires'),
        ('Visiteur', 'Accès en lecture seule'),
    ]

    perms_data = [
        ('project.create', 'Créer un projet', 'projects'),
        ('project.edit', 'Modifier un projet', 'projects'),
        ('project.delete', 'Supprimer un projet', 'projects'),
        ('project.view', 'Voir les projets', 'projects'),
        ('document.upload', 'Déposer des documents', 'documents'),
        ('document.download', 'Télécharger des documents', 'documents'),
        ('document.delete', 'Supprimer des documents', 'documents'),
        ('document.view', 'Consulter des documents', 'documents'),
        ('member.invite', 'Inviter des membres', 'members'),
        ('member.manage', 'Gérer les membres', 'members'),
        ('report.create', 'Créer des rapports', 'reports'),
        ('report.view', 'Voir les rapports', 'reports'),
        ('alert.create', 'Créer des alertes', 'alerts'),
        ('stats.edit', 'Modifier les statistiques', 'stats'),
        ('stats.view', 'Voir les statistiques', 'stats'),
        ('admin.panel', 'Accès panneau admin', 'admin'),
        ('task.create', 'Créer des tâches', 'tasks'),
        ('task.edit', 'Modifier des tâches', 'tasks'),
    ]

    perms = {}
    for code, name, module in perms_data:
        p = Permission(code=code, name=name, module=module)
        db.session.add(p)
        perms[code] = p

    db.session.flush()

    all_perms = list(perms.values())
    basic_perms = [perms[c] for c in ['project.view', 'document.view', 'document.download', 'report.view', 'stats.view']]
    client_perms = basic_perms[:]
    worker_perms = [perms[c] for c in ['project.view', 'document.view', 'document.upload', 'alert.create']]
    engineer_perms = [perms[c] for c in [
        'project.view', 'project.edit', 'document.upload', 'document.download',
        'document.view', 'report.create', 'report.view', 'alert.create',
        'stats.view', 'task.create', 'task.edit'
    ]]
    conductor_perms = engineer_perms + [perms['member.invite']]
    chef_perms = conductor_perms + [perms['member.manage']]

    role_perm_map = {
        'Administrateur': all_perms,
        'Ingénieur': engineer_perms,
        'Architecte': engineer_perms,
        'Conducteur travaux': conductor_perms,
        'Chef de chantier': chef_perms,
        'Technicien': worker_perms,
        'Client': client_perms,
        'Ouvrier': worker_perms,
        'Maçon': worker_perms,
        'Électricien': worker_perms,
        'Plombier': worker_perms,
        'Visiteur': basic_perms,
    }

    created_roles = {}
    for name, desc in roles_data:
        r = Role(name=name, description=desc)
        r.permissions = role_perm_map.get(name, basic_perms)
        db.session.add(r)
        created_roles[name] = r

    company = Company(name='BuildTech Sarl', type='BTP', email='contact@buildtech.cm', phone='+237 6XX XXX XXX')
    db.session.add(company)
    db.session.flush()

    admin = User(
        first_name='Admin', last_name='Système',
        username='admin', email='admin@chantier.cm',
        job_title='Administrateur', speciality='Administration',
        status='active', email_verified=True,
        company_id=company.id
    )
    admin.set_password('Admin2024!')
    admin.roles.append(created_roles['Administrateur'])
    db.session.add(admin)

    users_demo = [
        ('Jean', 'Mbarga', 'jmbarga', 'jean.mbarga@chantier.cm', 'Ingénieur Génie Civil', 'Ingénieur', 'Ingénieur'),
        ('Marie', 'Essomba', 'messomba', 'marie.essomba@chantier.cm', 'Architecte', 'Architecte', 'Architecte'),
        ('Paul', 'Nkemdirim', 'pnkemdirim', 'paul.nkemdirim@chantier.cm', 'Chef de Chantier', 'Chef de chantier', 'Chef de chantier'),
        ('Sophie', 'Atangana', 'satangana', 'sophie.atangana@chantier.cm', 'Cliente', 'Client', 'Client'),
    ]
    for fname, lname, uname, email, title, speciality, role_name in users_demo:
        u = User(first_name=fname, last_name=lname, username=uname, email=email,
                 job_title=title, speciality=speciality, status='active',
                 email_verified=True, company_id=company.id)
        u.set_password('Demo2024!')
        u.roles.append(created_roles[role_name])
        db.session.add(u)

    db.session.commit()
    print("Données initiales créées avec succès.")
